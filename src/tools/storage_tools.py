"""
LangChain tools for storage operations (deduplication, Excel, Google Drive).
Wraps storage modules as agent-callable tools.
"""

import logging
from typing import List, Dict
from langchain.tools import tool

from src.storage.deduplication import JobDeduplicator
from src.storage.excel_builder import ExcelBuilder
from src.storage.google_drive import GoogleDriveClient
from src.config.settings import Settings

logger = logging.getLogger(__name__)


@tool
async def deduplicate_jobs_tool(jobs: List[Dict]) -> List[Dict]:
    """
    Remove duplicate job postings using URL and content-based deduplication.
    
    This tool:
    1. Checks SQLite database for previously seen job URLs
    2. Uses fuzzy matching on (title + company + location) to detect duplicates
    3. Returns only new, unique jobs
    4. Stores new job signatures in database
    
    Args:
        jobs: List of job dictionaries to deduplicate
    
    Returns:
        List of unique, new jobs not seen in previous runs
    """
    try:
        settings = Settings()
        from pathlib import Path
        db_path = Path("data/jobs.db")
        deduplicator = JobDeduplicator(db_path=db_path)
        
        logger.info(f"Deduplicating {len(jobs)} jobs")
        
        # Convert to JobListing format if needed
        from src.scrapers.base_scraper import JobListing
        job_listings = []
        for job in jobs:
            if not isinstance(job, JobListing):
                # Ensure field name compatibility (handle both 'url' and 'job_url')
                job_data = job.copy()
                if 'url' in job_data and 'job_url' not in job_data:
                    job_data['job_url'] = job_data.pop('url')
                if 'posted_date' in job_data and 'date_posted' not in job_data:
                    job_data['date_posted'] = job_data.pop('posted_date')
                
                try:
                    job_listings.append(JobListing(**job_data))
                except TypeError as e:
                    logger.warning(f"Skipping job due to format error: {str(e)}")
                    logger.debug(f"Job data: {job_data}")
                    continue
            else:
                job_listings.append(job)
        
        if not job_listings:
            logger.warning("No valid jobs to deduplicate")
            return jobs
        
        unique_jobs = deduplicator.filter_duplicates(job_listings)
        
        duplicates_removed = len(job_listings) - len(unique_jobs)
        logger.info(f"Deduplication complete: {len(unique_jobs)} unique jobs ({duplicates_removed} duplicates removed)")
        
        return unique_jobs
        
    except Exception as e:
        logger.error(f"Deduplication failed: {str(e)}")
        return jobs  # Return all jobs if deduplication fails


@tool
async def build_excel_tool(
    matched_jobs: List[Dict],
    output_filename: str = None
) -> str:
    """
    Build comprehensive Excel report with all matched jobs.
    
    Creates a .xlsx file with columns:
    - Job Title, Company, Location, Salary, Posted Date
    - Match Score, Confidence Level, Match Reasons
    - Job Description, URL, Source
    - Document Paths (CV, Cover Letter)
    
    Args:
        matched_jobs: List of matched and enriched jobs
        output_filename: Custom filename (optional, auto-generated if None)
    
    Returns:
        Path to generated Excel file (e.g., "output/jobs_20260226_143022.xlsx")
    """
    try:
        settings = Settings()
        from pathlib import Path
        output_dir = Path("output")
        builder = ExcelBuilder(output_dir=output_dir)
        
        logger.info(f"Building Excel report for {len(matched_jobs)} jobs")
        
        # Convert to expected format if needed
        from src.scrapers.base_scraper import JobListing
        job_listings = []
        scores_dict = {}
        
        for job in matched_jobs:
            # Ensure field name compatibility
            job_data = job.copy() if isinstance(job, dict) else dict(job)
            if 'url' in job_data and 'job_url' not in job_data:
                job_data['job_url'] = job_data.pop('url')
            if 'posted_date' in job_data and 'date_posted' not in job_data:
                job_data['date_posted'] = job_data.pop('posted_date')
            
            if not isinstance(job, JobListing):
                try:
                    job_listings.append(JobListing(**job_data))
                except TypeError as e:
                    logger.warning(f"Skipping job in Excel due to format error: {str(e)}")
                    continue
            else:
                job_listings.append(job)
            
        # Build scores dictionary for Excel builder
            job_id = job.get("job_id", str(hash(job.get("job_url", ""))))
            match_score = job.get("match_score", 51)  # Default to 51 if no match score (ensures jobs appear in Excel)
            match_reasons = job.get("match_reasons", ["Not yet matched"])
            scores_dict[job_id] = (match_score, match_reasons)
        
        excel_path = builder.build_report(
            jobs=job_listings,
            scores=scores_dict
        )
        
        logger.info(f"Excel report created: {excel_path}")
        return excel_path
        
    except Exception as e:
        logger.error(f"Excel building failed: {str(e)}")
        raise


@tool
async def upload_to_drive_tool(file_path: str, folder_name: str = "AutoApply Reports") -> str:
    """
    Upload file to Google Drive (requires OAuth2 credentials.json).
    
    Creates folder structure: AutoApply/<date>/<folder_name>/
    and uploads the file to that location.
    
    Args:
        file_path: Path to file to upload (Excel report, cover letter, etc.)
        folder_name: Google Drive folder name (default: "AutoApply Reports")
    
    Returns:
        Google Drive file URL, "skipped" if not configured, or "failed" on error
    """
    try:
        from pathlib import Path
        settings = Settings()
        from src.config.guardrails import GuardrailsEnforcer
        guardrails = GuardrailsEnforcer(settings)
        
        # Check if file exists
        if not Path(file_path).exists():
            logger.error(f"File not found: {file_path}")
            return "failed"
        
        # Initialize Google Drive client
        drive_client = GoogleDriveClient(settings, guardrails)
        initialized = await drive_client.initialize()
        
        if not initialized:
            logger.info("Google Drive upload skipped (not configured)")
            return "skipped"
        
        # Upload file
        file_url = await drive_client.upload_file(file_path, folder_name)
        
        if file_url:
            logger.info(f"✅ File uploaded to Google Drive: {file_url}")
            return file_url
        else:
            logger.warning("Google Drive upload returned no URL")
            return "failed"
        
    except Exception as e:
        logger.warning(f"Google Drive upload failed: {str(e)}")
        return "failed"
