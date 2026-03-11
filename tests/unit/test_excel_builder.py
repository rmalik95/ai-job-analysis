"""
Unit tests for Excel builder.
Validates Excel output structure and formatting.
"""

import pytest
from pathlib import Path
import openpyxl

from src.storage.excel_builder import ExcelBuilder
from src.scrapers.base_scraper import JobListing


class TestExcelBuilder:
    """Test suite for Excel report builder."""
    
    @pytest.fixture
    def sample_jobs(self):
        """Generate sample jobs for testing."""
        jobs = []
        for i in range(50):
            jobs.append(JobListing(
                job_id=f"test_job_{i}",
                title=f"Job Title {i}",
                company=f"Company {i}",
                location="London",
                job_board="TestBoard",
                job_url=f"https://example.com/job{i}",
                description=f"Job description {i}",
                salary="£50,000 - £60,000"
            ))
        return jobs
    
    @pytest.fixture
    def sample_scores(self, sample_jobs):
        """Generate sample scores for jobs."""
        return {
            job["job_id"]: (60.0 + i, ["Python", "Data Science", "ML"])
            for i, job in enumerate(sample_jobs)
        }
    
    def test_excel_generation(self, tmp_path, sample_jobs, sample_scores):
        """
        UT-07: Generate Excel for 50 jobs >50%.
        Pass criteria: Excel file created; all 12 columns present; no NaN values; opens without error.
        """
        builder = ExcelBuilder(tmp_path)
        excel_path = builder.build_report(sample_jobs, sample_scores)
        
        # Verify file exists
        assert Path(excel_path).exists()
        
        # Verify file can be opened
        wb = openpyxl.load_workbook(excel_path)
        ws = wb.active
        
        # Verify all 12 columns are present
        assert ws.max_column == 12
        
        # Verify headers match expected columns
        headers = [cell.value for cell in ws[1]]
        assert headers == ExcelBuilder.COLUMNS
        
        # Verify no None/NaN values in data rows
        for row in ws.iter_rows(min_row=2, values_only=True):
            for idx, cell in enumerate(row):
                # Allow empty Drive links for jobs <75%
                if idx == 9:  # Google Drive Link column
                    continue
                assert cell is not None
        
        wb.close()
    
    def test_excel_column_formatting(self, tmp_path, sample_jobs, sample_scores):
        """Verify Excel has proper formatting and color coding."""
        # TODO: Test color coding for high scores
        # TODO: Test hyperlink formatting for URLs
        pass
