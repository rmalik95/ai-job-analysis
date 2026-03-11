"""
Totaljobs.com scraper implementation.
Phase 2.
"""

import logging
from typing import List
import httpx
from bs4 import BeautifulSoup

from src.scrapers.base_scraper import BaseScraper, JobListing


logger = logging.getLogger(__name__)


class TotaljobsScraper(BaseScraper):
    """Scraper for Totaljobs.com job board."""
    
    BASE_URL = "https://www.totaljobs.com"
    
    async def scrape(self) -> List[JobListing]:
        """
        Scrape jobs from Totaljobs.
        
        Returns:
            List of JobListing objects
        """
        jobs = []
        
        try:
            search_keywords = self.config.get("search_keywords", [])
            locations = self.config.get("locations", [])
            
            for keyword in search_keywords:
                for location in locations:
                    logger.info(f"Scraping Totaljobs for '{keyword}' in '{location}'")
                    batch = await self._scrape_search(keyword, location)
                    jobs.extend(batch)
                    await self._random_delay()
            
            logger.info(f"Totaljobs scraper completed: {len(jobs)} jobs found")
            return jobs
            
        except Exception as e:
            return await self._handle_error(e, "Totaljobs")
    
    async def _scrape_search(self, keyword: str, location: str) -> List[JobListing]:
        """Scrape a single search query from Totaljobs."""
        jobs = []
        
        # Build Totaljobs search URL
        search_url = f"{self.BASE_URL}/jobs"
        params = {
            "Keywords": keyword,
            "Location": location
        }
        
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            try:
                headers = {
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                    "Accept": "text/html,application/xhtml+xml",
                    "Accept-Language": "en-GB,en;q=0.9"
                }
                
                response = await client.get(search_url, headers=headers, params=params)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.text, "html.parser")
                
                # Totaljobs uses div elements for job cards
                job_cards = soup.find_all("div", class_=lambda x: x and "job" in x.lower())
                
                logger.info(f"Found {len(job_cards)} job cards on Totaljobs")
                
                for card in job_cards[:self.config.get("max_results", 50)]:
                    try:
                        job = self._parse_job_card(card, keyword, location)
                        if job:
                            jobs.append(job)
                    except Exception as e:
                        logger.debug(f"Failed to parse Totaljobs job card: {str(e)}")
                        continue
                
                logger.info(f"Scraped {len(jobs)} jobs from Totaljobs")
                
            except httpx.HTTPStatusError as e:
                logger.warning(f"Totaljobs HTTP error {e.response.status_code}")
            except Exception as e:
                logger.error(f"Totaljobs scraping error: {str(e)}")
        
        return jobs
    
    def _parse_job_card(self, card_html, keyword: str, location: str) -> JobListing:
        """Parse a single Totaljobs job card."""
        try:
            # Extract title and URL
            title_elem = card_html.find("h2") or card_html.find("a", class_=lambda x: x and "job" in x.lower() and "title" in x.lower())
            if not title_elem:
                return None
            
            title_link = title_elem.find("a") if title_elem.name != "a" else title_elem
            if not title_link:
                return None
            
            title = title_link.get_text(strip=True)
            job_url = title_link.get("href", "")
            if job_url and not job_url.startswith("http"):
                job_url = self.BASE_URL + job_url
            
            job_id = f"totaljobs_{hash(job_url) % 1000000}"
            
            # Extract company
            company_elem = card_html.find(class_=lambda x: x and "company" in x.lower() or x and "employer" in x.lower())
            company = company_elem.get_text(strip=True) if company_elem else "Unknown Company"
            
            # Extract location
            location_elem = card_html.find(class_=lambda x: x and "location" in x.lower())
            location_text = location_elem.get_text(strip=True) if location_elem else location
            
            # Extract salary
            salary_elem = card_html.find(class_=lambda x: x and "salary" in x.lower())
            salary = salary_elem.get_text(strip=True) if salary_elem else None
            
            # Extract description
            desc_elem = card_html.find(class_=lambda x: x and "description" in x.lower() or x and "snippet" in x.lower())
            description = desc_elem.get_text(strip=True) if desc_elem else title
            
            return JobListing(
                job_id=job_id,
                title=title,
                company=company,
                location=location_text,
                job_board="totaljobs",
                job_url=job_url,
                description=description,
                date_posted=None,
                salary=salary
            )
            
        except Exception as e:
            logger.debug(f"Error parsing Totaljobs job card: {str(e)}")
            return None
