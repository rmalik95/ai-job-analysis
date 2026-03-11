"""
Job deduplication using SQLite.
Prevents processing duplicate listings across runs.
"""

import logging
import sqlite3
from pathlib import Path
from typing import List, Set

from src.scrapers.base_scraper import JobListing


logger = logging.getLogger(__name__)


class JobDeduplicator:
    """Manages job ID deduplication using SQLite."""
    
    def __init__(self, db_path: Path):
        """
        Initialize deduplicator.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self._ensure_database()
    
    def _ensure_database(self):
        """Create database and tables if they don't exist."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS seen_jobs (
                job_id TEXT PRIMARY KEY,
                job_url TEXT NOT NULL,
                job_board TEXT NOT NULL,
                first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                seen_count INTEGER DEFAULT 1
            )
        """)
        
        conn.commit()
        conn.close()
        
        logger.info(f"Deduplication database initialized at {self.db_path}")
    
    def filter_duplicates(self, jobs: List[JobListing]) -> List[JobListing]:
        """
        Filter out jobs that have been seen before.
        
        Args:
            jobs: List of JobListing objects
        
        Returns:
            List of new jobs (not previously seen)
        """
        if not jobs:
            return []
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        seen_ids = self._get_seen_ids(cursor)
        new_jobs = []
        
        for job in jobs:
            job_id = job["job_id"]
            
            if job_id in seen_ids:
                # Update last_seen and increment count
                cursor.execute("""
                    UPDATE seen_jobs
                    SET last_seen = CURRENT_TIMESTAMP,
                        seen_count = seen_count + 1
                    WHERE job_id = ?
                """, (job_id,))
                logger.debug(f"Duplicate job filtered: {job['title']} at {job['company']}")
            else:
                # New job - add to database
                cursor.execute("""
                    INSERT INTO seen_jobs (job_id, job_url, job_board)
                    VALUES (?, ?, ?)
                """, (job_id, job["job_url"], job["job_board"]))
                new_jobs.append(job)
        
        conn.commit()
        conn.close()
        
        logger.info(
            f"Deduplication: {len(new_jobs)} new jobs, "
            f"{len(jobs) - len(new_jobs)} duplicates filtered"
        )
        
        return new_jobs
    
    def _get_seen_ids(self, cursor: sqlite3.Cursor) -> Set[str]:
        """Get set of all previously seen job IDs."""
        cursor.execute("SELECT job_id FROM seen_jobs")
        return {row[0] for row in cursor.fetchall()}
    
    def get_stats(self) -> dict:
        """Get deduplication statistics."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM seen_jobs")
        total_jobs = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM seen_jobs WHERE seen_count > 1")
        repeated_jobs = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            "total_unique_jobs": total_jobs,
            "repeated_jobs": repeated_jobs
        }
