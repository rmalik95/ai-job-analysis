"""
Google Drive integration.
Uploads documents and manages folder structure.
"""

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, List

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

from src.config.settings import Settings
from src.config.guardrails import GuardrailsEnforcer


logger = logging.getLogger(__name__)

# Google Drive API scopes
SCOPES = ['https://www.googleapis.com/auth/drive.file']


class GoogleDriveClient:
    """Manages Google Drive uploads and folder organization."""
    
    def __init__(self, settings: Settings, guardrails: GuardrailsEnforcer):
        """Initialize Google Drive client."""
        self.settings = settings
        self.guardrails = guardrails
        self.service = None
        self.root_folder_id = None
        self.folder_cache = {}  # Cache folder IDs to avoid duplicate lookups
    
    async def initialize(self):
        """Initialize Google Drive API client with OAuth2."""
        try:
            creds = None
            token_path = Path("token.json")
            credentials_path = Path(self.settings.drive.credentials_path)
            
            # Check if credentials.json exists
            if not credentials_path.exists():
                logger.warning(f"Google Drive credentials not found at {credentials_path}")
                logger.info("Google Drive integration disabled. To enable:")
                logger.info("  1. Enable Google Drive API in Google Cloud Console")
                logger.info("  2. Download OAuth2 credentials as 'credentials.json'")
                logger.info("  3. Place credentials.json in project root")
                return False
            
            # Load existing token if available
            if token_path.exists():
                creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
            
            # Refresh or authenticate if needed
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    logger.info("Refreshing Google Drive credentials...")
                    creds.refresh(Request())
                else:
                    logger.info("Starting Google Drive OAuth2 authentication...")
                    flow = InstalledAppFlow.from_client_secrets_file(
                        str(credentials_path), SCOPES
                    )
                    creds = flow.run_local_server(port=0)
                
                # Save credentials for future use
                with open(token_path, 'w') as token:
                    token.write(creds.to_json())
                logger.info("Google Drive credentials saved to token.json")
            
            # Build Drive service
            self.service = build('drive', 'v3', credentials=creds)
            logger.info("✅ Google Drive API initialized successfully")
            
            # Get or create root folder
            self.root_folder_id = await self._get_or_create_root_folder()
            logger.info(f"Root folder ID: {self.root_folder_id}")
            
            return True
            
        except Exception as e:
            logger.error(f"Google Drive initialization failed: {str(e)}")
            return False
    
    async def upload_file(
        self,
        file_path: str,
        folder_name: str = "AutoApply Reports"
    ) -> str:
        """
        Upload a single file to Google Drive.
        
        Args:
            file_path: Path to file to upload
            folder_name: Target folder name (default: "AutoApply Reports")
        
        Returns:
            Google Drive file URL or empty string on failure
        """
        if not self.service:
            logger.warning("Google Drive not initialized - cannot upload")
            return ""
        
        try:
            file_path_obj = Path(file_path)
            if not file_path_obj.exists():
                logger.error(f"File not found: {file_path}")
                return ""
            
            # Get or create run folder
            run_date = datetime.now().strftime("%Y-%m-%d")
            folder_id = await self._create_folder_structure(run_date, folder_name)
            
            # Upload file
            file_metadata = {
                'name': file_path_obj.name,
                'parents': [folder_id]
            }
            
            media = MediaFileUpload(str(file_path), resumable=True)
            
            file = self.service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id, webViewLink'
            ).execute()
            
            file_url = file.get('webViewLink', '')
            logger.info(f"✅ Uploaded {file_path_obj.name} to Google Drive")
            logger.info(f"   URL: {file_url}")
            
            return file_url
            
        except HttpError as e:
            logger.error(f"Google Drive upload failed: {str(e)}")
            return ""
        except Exception as e:
            logger.error(f"File upload error: {str(e)}")
            return ""
    
    async def upload_documents(
        self,
        job_id: str,
        company_name: str,
        cover_letter_path: str,
        cv_path: str
    ) -> str:
        """
        Upload cover letter and CV to Google Drive.
        
        Args:
            job_id: Unique job identifier
            company_name: Company name for folder organization
            cover_letter_path: Path to cover letter .docx
            cv_path: Path to CV variant .docx
        
        Returns:
            URL to Google Drive folder containing documents
        """
        if not self.service:
            logger.warning("Google Drive not initialized - cannot upload documents")
            return ""
        
        try:
            # Create folder structure: AutoApply/<date>/<company>/
            run_date = datetime.now().strftime("%Y-%m-%d")
            folder_id = await self._create_folder_structure(run_date, company_name)
            
            # Upload cover letter if it exists
            if cover_letter_path and Path(cover_letter_path).exists():
                await self._upload_single_file(cover_letter_path, folder_id)
            
            # Upload CV if it exists
            if cv_path and Path(cv_path).exists():
                await self._upload_single_file(cv_path, folder_id)
            
            # Get folder URL
            folder = self.service.files().get(
                fileId=folder_id,
                fields='webViewLink'
            ).execute()
            
            folder_url = folder.get('webViewLink', '')
            logger.info(f"✅ Documents uploaded to: {folder_url}")
            
            return folder_url
            
        except Exception as e:
            logger.error(f"Document upload failed: {str(e)}")
            return ""
    
    async def _get_or_create_root_folder(self) -> str:
        """
        Get or create the root AutoApply folder.
        
        Returns:
            Folder ID of the root folder
        """
        folder_name = self.settings.drive.root_folder_name
        
        # Search for existing folder
        try:
            results = self.service.files().list(
                q=f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false",
                spaces='drive',
                fields='files(id, name)'
            ).execute()
            
            files = results.get('files', [])
            if files:
                logger.info(f"Found existing root folder: {folder_name}")
                return files[0]['id']
            
            # Create new folder
            file_metadata = {
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder'
            }
            
            folder = self.service.files().create(
                body=file_metadata,
                fields='id'
            ).execute()
            
            logger.info(f"Created root folder: {folder_name}")
            return folder['id']
            
        except HttpError as e:
            logger.error(f"Failed to create root folder: {str(e)}")
            raise
    
    async def _create_folder_structure(self, run_date: str, subfolder_name: str) -> str:
        """
        Create folder structure: AutoApply/<RunDate>/<SubfolderName>/
        
        Args:
            run_date: Date of the run (YYYY-MM-DD)
            subfolder_name: Name of the subfolder (e.g., company name or "Reports")
        
        Returns:
            Folder ID of the final subfolder
        """
        try:
            # Get or create date folder
            date_folder_id = await self._get_or_create_folder(run_date, self.root_folder_id)
            
            # Get or create company/report folder
            final_folder_id = await self._get_or_create_folder(subfolder_name, date_folder_id)
            
            return final_folder_id
            
        except Exception as e:
            logger.error(f"Failed to create folder structure: {str(e)}")
            raise
    
    async def _get_or_create_folder(self, folder_name: str, parent_id: str) -> str:
        """
        Get or create a folder with the given name under the parent.
        
        Args:
            folder_name: Name of the folder to create
            parent_id: Parent folder ID
        
        Returns:
            Folder ID
        """
        cache_key = f"{parent_id}/{folder_name}"
        
        # Check cache first
        if cache_key in self.folder_cache:
            return self.folder_cache[cache_key]
        
        try:
            # Search for existing folder
            query = f"name='{folder_name}' and '{parent_id}' in parents and mimeType='application/vnd.google-apps.folder' and trashed=false"
            results = self.service.files().list(
                q=query,
                spaces='drive',
                fields='files(id, name)'
            ).execute()
            
            files = results.get('files', [])
            if files:
                folder_id = files[0]['id']
                self.folder_cache[cache_key] = folder_id
                return folder_id
            
            # Create new folder
            file_metadata = {
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder',
                'parents': [parent_id]
            }
            
            folder = self.service.files().create(
                body=file_metadata,
                fields='id'
            ).execute()
            
            folder_id = folder['id']
            self.folder_cache[cache_key] = folder_id
            logger.debug(f"Created folder: {folder_name}")
            
            return folder_id
            
        except HttpError as e:
            logger.error(f"Failed to create folder {folder_name}: {str(e)}")
            raise
    
    async def _upload_single_file(self, file_path: str, folder_id: str) -> Dict:
        """
        Upload a single file to Google Drive.
        
        Args:
            file_path: Path to file
            folder_id: Parent folder ID
        
        Returns:
            File metadata dictionary
        """
        try:
            file_path_obj = Path(file_path)
            
            file_metadata = {
                'name': file_path_obj.name,
                'parents': [folder_id]
            }
            
            media = MediaFileUpload(str(file_path), resumable=True)
            
            file = self.service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id, name, webViewLink'
            ).execute()
            
            logger.info(f"   ✅ Uploaded: {file_path_obj.name}")
            return file
            
        except HttpError as e:
            logger.error(f"Failed to upload {file_path}: {str(e)}")
            raise
