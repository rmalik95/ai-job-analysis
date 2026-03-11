"""
LangChain tools for job board scraping.
Wraps existing scraper modules as agent-callable tools.
"""

import asyncio
import logging
from typing import List, Dict
from langchain.tools import tool

from src.scrapers.reed_scraper import ReedScraper
from src.scrapers.linkedin_scraper import LinkedInScraper
from src.scrapers.indeed_scraper import IndeedScraper
from src.scrapers.totaljobs_scraper import TotaljobsScraper
from src.config.settings import Settings

logger = logging.getLogger(__name__)


@tool
async def scrape_reed_tool(keywords: str = "Python Developer", location: str = "London") -> List[Dict]:
    """
    Scrape job listings from Reed.co.uk job board.
    
    Args:
        keywords: Job search keywords (default: "Python Developer")
        location: Job location (default: "London")
    
    Returns:
        List of job dictionaries with keys: title, company, location, salary, description, url, posted_date
    """
    try:
        settings = Settings()
        scraper = ReedScraper(settings)
        jobs = await scraper.scrape(keywords=keywords, location=location)
        logger.info(f"Reed scraper found {len(jobs)} jobs")
        return jobs
    except Exception as e:
        logger.error(f"Reed scraper failed: {str(e)}")
        return []


@tool
async def scrape_linkedin_tool(keywords: str = "Python Developer", location: str = "London") -> List[Dict]:
    """
    Scrape job listings from LinkedIn job board.
    
    Args:
        keywords: Job search keywords (default: "Python Developer")
        location: Job location (default: "London")
    
    Returns:
        List of job dictionaries with keys: title, company, location, salary, description, url, posted_date
    """
    try:
        settings = Settings()
        scraper = LinkedInScraper(settings)
        jobs = await scraper.scrape(keywords=keywords, location=location)
        logger.info(f"LinkedIn scraper found {len(jobs)} jobs")
        return jobs
    except Exception as e:
        logger.error(f"LinkedIn scraper failed: {str(e)}")
        return []


@tool
async def scrape_indeed_tool(keywords: str = "Python Developer", location: str = "London") -> List[Dict]:
    """
    Scrape job listings from Indeed.co.uk job board.
    
    Args:
        keywords: Job search keywords (default: "Python Developer")
        location: Job location (default: "London")
    
    Returns:
        List of job dictionaries with keys: title, company, location, salary, description, url, posted_date
    """
    try:
        settings = Settings()
        scraper = IndeedScraper(settings)
        jobs = await scraper.scrape(keywords=keywords, location=location)
        logger.info(f"Indeed scraper found {len(jobs)} jobs")
        return jobs
    except Exception as e:
        logger.error(f"Indeed scraper failed: {str(e)}")
        return []


@tool
async def scrape_totaljobs_tool(keywords: str = "Python Developer", location: str = "London") -> List[Dict]:
    """
    Scrape job listings from Totaljobs.com job board.
    
    Args:
        keywords: Job search keywords (default: "Python Developer")
        location: Job location (default: "London")
    
    Returns:
        List of job dictionaries with keys: title, company, location, salary, description, url, posted_date
    """
    try:
        settings = Settings()
        scraper = TotaljobsScraper(settings)
        jobs = await scraper.scrape(keywords=keywords, location=location)
        logger.info(f"Totaljobs scraper found {len(jobs)} jobs")
        return jobs
    except Exception as e:
        logger.error(f"Totaljobs scraper failed: {str(e)}")
        return []


@tool
async def scrape_all_jobs_tool(keywords: str = "Python Developer", location: str = "London", use_mock_data: bool = False) -> List[Dict]:
    """
    Scrape job listings from ALL configured job boards (Reed, LinkedIn, Indeed, Totaljobs).
    This is the primary tool for comprehensive job searching.
    
    Args:
        keywords: Job search keywords (default: "Python Developer")
        location: Job location (default: "London")
        use_mock_data: If True, return mock data for testing (default: False for real scraping)
    
    Returns:
        Combined list of jobs from all job boards with source attribution
    """
    logger.info(f"Starting comprehensive job scraping: keywords='{keywords}', location='{location}'")
    
    # Check if we should use mock data (for demo/testing)
    import os
    use_mock = use_mock_data or os.getenv("USE_MOCK_SCRAPING", "").lower() == "true"
    
    if use_mock:
        # MOCK DATA for demonstration/testing
        mock_jobs = [
            {
                "job_id": "reed_001",
                "title": f"Senior {keywords} Engineer",
                "company": "Tech Innovations Ltd",
                "location": location,
                "salary": "£60,000 - £80,000",
                "description": f"Exciting opportunity for a {keywords} to join our growing team. Must have 5+ years experience with Python, Django, FastAPI, PostgreSQL, and AWS. Remote-friendly with office in {location}.",
                "job_url": "https://www.reed.co.uk/jobs/senior-python-engineer/12345",
                "date_posted": "2026-02-25",
                "job_board": "reed"
            },
            {
                "job_id": "linkedin_002",
                "title": f"{keywords} - Full Stack",
                "company": "Digital Solutions UK",
                "location": location,
                "salary": "£50,000 - £70,000",
                "description": f"We are looking for a talented {keywords} to work on cutting-edge web applications. Tech stack: Python, React, Docker, Kubernetes. Hybrid working 3 days office, 2 days WFH.",
                "job_url": "https://www.linkedin.com/jobs/view/12346",
                "date_posted": "2026-02-24",
                "job_board": "linkedin"
            },
            {
                "job_id": "indeed_003",
                "title": f"Lead {keywords}",
                "company": "Finance Corp",
                "location": location,
                "salary": "£75,000 - £95,000",
                "description": f"Join our fintech team as a Lead {keywords}. Build scalable trading systems with Python, Pandas, NumPy. Experience with financial data required. Excellent benefits package.",
                "job_url": "https://www.indeed.co.uk/viewjob?jk=12347",
                "date_posted": "2026-02-23",
                "job_board": "indeed"
            },
            {
                "job_id": "totaljobs_004 ",
                "title": f"{keywords} - Machine Learning",
                "company": "AI Research Labs",
                "location": location,
                "salary": "£65,000 - £85,000",
                "description": f"{keywords} role focusing on ML/AI applications. TensorFlow, PyTorch, scikit-learn experience required. PhD preferred but not essential. Sponsorship available.",
                "job_url": "https://www.totaljobs.com/job/12348",
                "date_posted": "2026-02-26",
                "job_board": "totaljobs"
            },
            {
                "job_id": "reed_005",
                "title": f"Junior {keywords}",
                "company": "Startup Ventures",
                "location": location,
                "salary": "£35,000 - £45,000",
                "description": f"Graduate or junior {keywords} opportunity. Learn from experienced team. Python, Flask, basic SQL knowledge needed. Great career progression.",
                "job_url": "https://www.reed.co.uk/jobs/junior-python-developer/12349",
                "date_posted": "2026-02-25",
                "job_board": "reed"
            }
        ]
        
        logger.info(f"[MOCK DATA] Returning {len(mock_jobs)} sample jobs for demonstration")
        return mock_jobs
    
    # REAL SCRAPING MODE
    logger.info("[REAL SCRAPING] Running actual job board scrapers")
    
    # Run all scrapers concurrently with explicit keyword/location config
    settings = Settings()
    
    # Temporarily override config with these specific keywords
    scraper_config = {
        "search_keywords": [keywords],
        "locations": [location],
        "max_results": 50
    }
    
    from src.scrapers.base_scraper import BaseScraper
    
    # Initialize scrapers
    reed = ReedScraper(settings)
    reed.config = scraper_config
    linkedin = LinkedInScraper(settings)
    linkedin.config = scraper_config
    indeed = IndeedScraper(settings)
    indeed.config = scraper_config
    totaljobs = TotaljobsScraper(settings)
    totaljobs.config = scraper_config
    
    # Run scrapers concurrently
    results = await asyncio.gather(
        reed.scrape(),
        linkedin.scrape(),
        indeed.scrape(),
        totaljobs.scrape(),
        return_exceptions=True
    )
    
    # Combine results
    all_jobs = []
    sources = ["reed", "linkedin", "indeed", "totaljobs"]
    
    for source, jobs in zip(sources, results):
        if isinstance(jobs, list):
            logger.info(f"[{source}] Retrieved {len(jobs)} jobs")
            all_jobs.extend(jobs)
        elif isinstance(jobs, Exception):
            logger.error(f"[{source}] Scraper failed: {str(jobs)}")
    
    logger.info(f"Total jobs scraped from all boards: {len(all_jobs)}")
    return all_jobs
