"""
Settings and configuration management.
Loads configuration from environment variables and YAML files.
"""

import os
from pathlib import Path
from typing import Dict, List, Optional

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field, field_validator


# Load environment variables
load_dotenv()


class ScraperConfig(BaseModel):
    """Configuration for individual job board scrapers."""
    
    name: str
    enabled: bool = True
    search_keywords: List[str]
    locations: List[str]
    max_results: int = 50
    delay_min: float = 2.0
    delay_max: float = 7.0


class EmailConfig(BaseModel):
    """Email configuration."""
    
    smtp_host: str = Field(default_factory=lambda: os.getenv("SMTP_HOST", "smtp.gmail.com"))
    smtp_port: int = Field(default_factory=lambda: int(os.getenv("SMTP_PORT", "587")))
    sender_email: str = Field(default_factory=lambda: os.getenv("SENDER_EMAIL", ""))
    recipient_email: str = Field(default_factory=lambda: os.getenv("RECIPIENT_EMAIL", ""))
    password: str = Field(default_factory=lambda: os.getenv("EMAIL_PASSWORD", ""))
    
    @field_validator("recipient_email")
    @classmethod
    def validate_recipient(cls, v):
        """Ensure recipient email is configured."""
        if not v:
            raise ValueError("RECIPIENT_EMAIL must be set in environment variables")
        return v


class AIConfig(BaseModel):
    """AI/LLM configuration."""
    
    # API Keys
    openai_api_key: str = Field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    anthropic_api_key: str = Field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", ""))
    groq_api_key: str = Field(default_factory=lambda: os.getenv("GROQ_API_KEY", ""))
    
    # Model Configuration
    provider: str = Field(default_factory=lambda: os.getenv("AI_PROVIDER", "groq"))  # groq, openai, or anthropic
    embedding_model: str = "text-embedding-3-large"
    llm_model: str = "llama-3.3-70b-versatile"  # Updated Groq model (replaces deprecated 3.1)
    max_tokens_per_run: int = 200000
    temperature: float = 0.7


class DriveConfig(BaseModel):
    """Google Drive configuration."""
    
    credentials_path: str = Field(default_factory=lambda: os.getenv("GOOGLE_CREDENTIALS_PATH", "credentials.json"))
    root_folder_name: str = "AutoApply"


class Settings(BaseModel):
    """Main application settings."""
    
    # Project paths
    project_root: Path = Field(default_factory=lambda: Path(__file__).parent.parent.parent)
    cv_path: str = Field(default_factory=lambda: os.getenv("CV_PATH", ""))
    
    # Component configs
    email: EmailConfig = Field(default_factory=EmailConfig)
    ai: AIConfig = Field(default_factory=AIConfig)
    drive: DriveConfig = Field(default_factory=DriveConfig)
    
    # Database
    db_path: Path = Field(default_factory=lambda: Path(__file__).parent.parent.parent / "data" / "autoapply.db")
    
    # Output paths
    logs_dir: Path = Field(default_factory=lambda: Path(__file__).parent.parent.parent / "logs")
    output_dir: Path = Field(default_factory=lambda: Path(__file__).parent.parent.parent / "output")
    
    # Guardrails
    allowed_email_recipients: List[str] = Field(default_factory=list)
    allowed_directories: List[Path] = Field(default_factory=list)
    max_emails_per_day: int = 3
    max_retries: int = 3
    
    # Scraper configurations (loaded from YAML)
    scrapers: Dict[str, ScraperConfig] = Field(default_factory=dict)
    
    class Config:
        arbitrary_types_allowed = True
    
    def __init__(self, **kwargs):
        """Initialize settings and load scraper configs."""
        super().__init__(**kwargs)
        self._load_scraper_config()
        self._setup_guardrails()
        self._ensure_directories()
    
    def _load_scraper_config(self):
        """Load scraper configuration from YAML."""
        config_path = self.project_root / "config" / "scraper_config.yaml"
        if config_path.exists():
            with open(config_path, "r") as f:
                config_data = yaml.safe_load(f)
                if "scrapers" in config_data:
                    self.scrapers = {
                        name: ScraperConfig(**scraper_data)
                        for name, scraper_data in config_data["scrapers"].items()
                    }
    
    def _setup_guardrails(self):
        """Set up security guardrails."""
        self.allowed_email_recipients = [self.email.recipient_email]
        self.allowed_directories = [
            self.logs_dir,
            self.output_dir,
            self.project_root / "data",
            self.project_root / "config"
        ]
    
    def _ensure_directories(self):
        """Create required directories if they don't exist."""
        for directory in [self.logs_dir, self.output_dir, self.project_root / "data"]:
            directory.mkdir(parents=True, exist_ok=True)
