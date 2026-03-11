# Test Deduplication Module

"""UT-03: Deduplication
Same job URL submitted twice in same run
Pass criteria: Second submission is silently dropped; job_count remains 1 in DB
"""

import pytest
from pathlib import Path

from src.storage.deduplication import JobDeduplicator
from src.scrapers.base_scraper import JobListing


class TestDeduplication:
    """Test suite for job deduplication."""
    
    @pytest.fixture
    def temp_db(self, tmp_path):
        """Create temporary database for testing."""
        db_path = tmp_path / "test.db"
        return db_path
    
    @pytest.fixture
    def deduplicator(self, temp_db):
        """Initialize deduplicator with temp DB."""
        return JobDeduplicator(temp_db)
    
    @pytest.fixture
    def sample_job(self):
        """Create sample job listing."""
        return JobListing(
            job_id="test_job_123",
            title="Data Scientist",
            company="Test Corp",
            location="London",
            job_board="TestBoard",
            job_url="https://example.com/job123",
            description="Test description"
        )
    
    def test_duplicate_job_filtered(self, deduplicator, sample_job):
        """
        UT-03: Same job URL submitted twice in same run.
        Pass criteria: Second submission is silently dropped; job_count remains 1.
        """
        # First submission - should be kept
        result1 = deduplicator.filter_duplicates([sample_job])
        assert len(result1) == 1
        
        # Second submission - should be filtered
        result2 = deduplicator.filter_duplicates([sample_job])
        assert len(result2) == 0
        
        # Verify only one entry in database
        stats = deduplicator.get_stats()
        assert stats["total_unique_jobs"] == 1
    
    def test_new_jobs_not_filtered(self, deduplicator, sample_job):
        """Verify new jobs are not filtered out."""
        job2 = JobListing(
            job_id="different_job",
            title="ML Engineer",
            company="Other Corp",
            location="Manchester",
            job_board="TestBoard",
            job_url="https://example.com/job456",
            description="Different description"
        )
        
        result = deduplicator.filter_duplicates([sample_job, job2])
        assert len(result) == 2
    
    def test_seen_count_increments(self, deduplicator, sample_job):
        """Verify seen_count increments for duplicate jobs."""
        # Submit same job 3 times
        deduplicator.filter_duplicates([sample_job])
        deduplicator.filter_duplicates([sample_job])
        deduplicator.filter_duplicates([sample_job])
        
        # All except first should be filtered
        stats = deduplicator.get_stats()
        assert stats["total_unique_jobs"] == 1
        assert stats["repeated_jobs"] == 1
