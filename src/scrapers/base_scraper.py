"""
Base scraper class defining the interface for all job board scrapers.
"""

import asyncio
import logging
import random
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, List, Optional

import httpx
from playwright.async_api import async_playwright, Page


logger = logging.getLogger(__name__)


class JobListing(Dict):
    """Structured job listing data."""
    
    def __init__(
        self,
        job_id: str,
        title: str,
        company: str,
        location: str,
        job_board: str,
        job_url: str,
        description: str,
        date_posted: Optional[str] = None,
        salary: Optional[str] = None,
        **kwargs
    ):
        super().__init__(
            job_id=job_id,
            title=title,
            company=company,
            location=location,
            job_board=job_board,
            job_url=job_url,
            description=description,
            date_posted=date_posted or datetime.now().isoformat(),
            salary=salary or "Not listed",
            **kwargs
        )


class BaseScraper(ABC):
    """Abstract base class for job board scrapers."""
    
    def __init__(self, config: Dict, delay_min: float = 2.0, delay_max: float = 7.0):
        """
        Initialize scraper.
        
        Args:
            config: Scraper configuration dictionary
            delay_min: Minimum delay between requests (seconds)
            delay_max: Maximum delay between requests (seconds)
        """
        self.config = config
        self.delay_min = delay_min
        self.delay_max = delay_max
        self.name = self.__class__.__name__
        
    @abstractmethod
    async def scrape(self) -> List[JobListing]:
        """
        Scrape jobs from the job board.
        
        Returns:
            List of JobListing objects
        """
        pass
    
    async def _random_delay(self):
        """Add random delay to avoid rate limiting."""
        delay = random.uniform(self.delay_min, self.delay_max)
        logger.debug(f"Delaying {delay:.2f} seconds...")
        await asyncio.sleep(delay)
    
    async def _handle_error(self, error: Exception, board_name: str) -> List[JobListing]:
        """
        Handle scraper errors gracefully per FR-05.
        
        Args:
            error: The exception that occurred
            board_name: Name of the job board
        
        Returns:
            Empty list (does not crash pipeline)
        """
        logger.error(
            f"Scraper error for {board_name}: {str(error)}",
            extra={
                "board": board_name,
                "error_type": type(error).__name__,
                "error_message": str(error)
            },
            exc_info=True
        )
        return []
    
    def _generate_job_id(self, job_url: str, board_name: str) -> str:
        """
        Generate a unique job ID from URL and board name.
        
        Args:
            job_url: Job posting URL
            board_name: Name of job board
        
        Returns:
            Unique job ID
        """
        import hashlib
        unique_string = f"{board_name}:{job_url}"
        return hashlib.md5(unique_string.encode()).hexdigest()
