"""
Reed.co.uk scraper implementation.
Phase 1 MVP - Primary scraper.
"""

import logging
from typing import List

from bs4 import BeautifulSoup
import httpx

from src.scrapers.base_scraper import BaseScraper, JobListing


logger = logging.getLogger(__name__)


class ReedScraper(BaseScraper):
    """Scraper for Reed.co.uk job board."""
    
    BASE_URL = "https://www.reed.co.uk"
    
    async def scrape(self) -> List[JobListing]:
        """
        Scrape jobs from Reed.co.uk.
        
        Returns:
            List of JobListing objects
        """
        jobs = []
        
        try:
            search_keywords = self.config.get("search_keywords", [])
            locations = self.config.get("locations", [])
            
            for keyword in search_keywords:
                for location in locations:
                    logger.info(f"Scraping Reed.co.uk for '{keyword}' in '{location}'")
                    batch = await self._scrape_search(keyword, location)
                    jobs.extend(batch)
                    await self._random_delay()
            
            logger.info(f"Reed scraper completed: {len(jobs)} jobs found")
            return jobs
            
        except Exception as e:
            return await self._handle_error(e, "Reed.co.uk")
    
    async def _scrape_search(self, keyword: str, location: str) -> List[JobListing]:
        """
        Scrape a single search query.
        
        Args:
            keyword: Search keyword
            location: Location filter
        
        Returns:
            List of jobs from this search
        """
        jobs = []
        
        # Build search URL
        keyword_slug = keyword.lower().replace(' ', '-')
        location_slug = location.lower().replace(' ', '-')
        search_url = f"{self.BASE_URL}/jobs/{keyword_slug}-jobs-in-{location_slug}"
        
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            try:
                # Add headers to avoid being blocked
                headers = {
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "en-GB,en;q=0.9",
                    "Referer": "https://www.reed.co.uk/"
                }
                
                response = await client.get(search_url, headers=headers)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.text, "html.parser")
                
                # Parse job listings from HTML
                # Reed uses <article> tags with class containing "job"
                job_cards = soup.find_all("article", class_=lambda x: x and "job" in x.lower())
                
                if not job_cards:
                    # Try alternative selector
                    job_cards = soup.find_all("div", class_=lambda x: x and "job-result" in x.lower())
                
                logger.info(f"Found {len(job_cards)} job cards on {search_url}")
                
                for card in job_cards[:self.config.get("max_results", 50)]:
                    try:
                        job = self._parse_job_card(card, keyword, location)
                        if job:
                            jobs.append(job)
                    except Exception as e:
                        logger.warning(f"Failed to parse job card: {str(e)}")
                        continue
                
                logger.info(f"Scraped {len(jobs)} jobs from Reed for '{keyword}' in '{location}'")
                
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 403:
                    logger.warning(f"403 Forbidden on Reed.co.uk - possible CAPTCHA or blocking")
                elif e.response.status_code == 404:
                    logger.warning(f"404 Not Found - search may have no results")
                else:
                    raise
            except Exception as e:
                logger.error(f"Reed scraping error: {str(e)}")
                raise
        
        return jobs
    
    def _parse_job_card(self, card_html, keyword: str, location: str) -> JobListing:
        """
        Parse a single job card HTML element.
        
        Args:
            card_html: BeautifulSoup element
            keyword: Search keyword (for context)
            location: Location filter (for context)
        
        Returns:
            JobListing object or None if parsing fails
        """
        try:
            # Extract job title and URL
            title_elem = card_html.find("h2") or card_html.find("h3") or card_html.find("a", class_=lambda x: x and "job-title" in x.lower())
            if not title_elem:
                return None
            
            title_link = title_elem.find("a") if title_elem.name != "a" else title_elem
            if not title_link:
                return None
            
            title = title_link.get_text(strip=True)
            job_url = title_link.get("href", "")
            if job_url and not job_url.startswith("http"):
                job_url = self.BASE_URL + job_url
            
            # Generate job_id from URL
            job_id = f"reed_{hash(job_url) % 1000000}"
            
            # Extract company name
            company_elem = card_html.find(class_=lambda x: x and "company" in x.lower())
            company = company_elem.get_text(strip=True) if company_elem else "Unknown Company"
            
            # Extract location
            location_elem = card_html.find(class_=lambda x: x and "location" in x.lower())
            location_text = location_elem.get_text(strip=True) if location_elem else location
            
            # Extract salary
            salary_elem = card_html.find(class_=lambda x: x and "salary" in x.lower())
            salary = salary_elem.get_text(strip=True) if salary_elem else None
            
            # Extract date posted
            date_elem = card_html.find(class_=lambda x: x and ("date" in x.lower() or "posted" in x.lower()))
            date_posted = date_elem.get_text(strip=True) if date_elem else None
            
            # Extract description snippet
            desc_elem = card_html.find(class_=lambda x: x and ("description" in x.lower() or "snippet" in x.lower()))
            description = desc_elem.get_text(strip=True) if desc_elem else title
            
            # Create JobListing
            return JobListing(
                job_id=job_id,
                title=title,
                company=company,
                location=location_text,
                job_board="reed",
                job_url=job_url,
                description=description,
                date_posted=date_posted,
                salary=salary
            )
            
        except Exception as e:
            logger.debug(f"Error parsing job card: {str(e)}")
            return None
