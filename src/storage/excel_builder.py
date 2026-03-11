"""
Excel report builder.
Creates structured .xlsx reports with job listings.
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from src.scrapers.base_scraper import JobListing


logger = logging.getLogger(__name__)


class ExcelBuilder:
    """Builds Excel reports for job listings."""
    
    COLUMNS = [
        "Serial No.",
        "Job Title",
        "Company",
        "Job Board",
        "Status",
        "Location",
        "Date Found",
        "Salary",
        "Job URL",
        "Google Drive Link",
        "Confidence Score",
        "Key Match Factors"
    ]
    
    def __init__(self, output_dir: Path):
        """
        Initialize Excel builder.
        
        Args:
            output_dir: Directory to save Excel files
        """
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def build_report(
        self,
        jobs: List[JobListing],
        scores: Dict[str, tuple],
        drive_links: Dict[str, str] = None
    ) -> str:
        """
        Build Excel report for jobs scoring >50%.
        
        Args:
            jobs: List of JobListing objects
            scores: Dict mapping job_id to (score, match_factors)
            drive_links: Dict mapping job_id to Google Drive folder URL
        
        Returns:
            Path to created Excel file
        """
        drive_links = drive_links or {}
        
        # Filter jobs >50%
        filtered_jobs = [
            job for job in jobs
            if job["job_id"] in scores and scores[job["job_id"]][0] > 50
        ]
        
        logger.info(f"Building Excel report for {len(filtered_jobs)} jobs (>50% match)")
        
        wb = Workbook()
        ws = wb.active
        ws.title = "Job Matches"
        
        # Write headers
        self._write_headers(ws)
        
        # Write job rows
        for idx, job in enumerate(filtered_jobs, start=1):
            self._write_job_row(ws, idx, job, scores, drive_links)
        
        # Auto-adjust column widths
        self._adjust_column_widths(ws)
        
        # Save file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"AutoApply_Report_{timestamp}.xlsx"
        filepath = self.output_dir / filename
        
        wb.save(filepath)
        logger.info(f"Excel report saved: {filepath}")
        
        return str(filepath)
    
    def _write_headers(self, ws):
        """Write column headers with formatting."""
        for col_idx, column_name in enumerate(self.COLUMNS, start=1):
            cell = ws.cell(row=1, column=col_idx, value=column_name)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            cell.alignment = Alignment(horizontal="center", vertical="center")
    
    def _write_job_row(
        self,
        ws,
        serial_no: int,
        job: JobListing,
        scores: Dict[str, tuple],
        drive_links: Dict[str, str]
    ):
        """Write a single job row."""
        row = serial_no + 1  # +1 for header row
        job_id = job["job_id"]
        score, factors = scores.get(job_id, (0, []))
        
        ws.cell(row=row, column=1, value=serial_no)
        ws.cell(row=row, column=2, value=job["title"])
        ws.cell(row=row, column=3, value=job["company"])
        ws.cell(row=row, column=4, value=job["job_board"])
        ws.cell(row=row, column=5, value="New")
        ws.cell(row=row, column=6, value=job["location"])
        ws.cell(row=row, column=7, value=job["date_posted"])
        ws.cell(row=row, column=8, value=job["salary"])
        ws.cell(row=row, column=9, value=job["job_url"])
        ws.cell(row=row, column=10, value=drive_links.get(job_id, ""))
        ws.cell(row=row, column=11, value=round(score, 1))
        ws.cell(row=row, column=12, value=", ".join(factors))
        
        # Color-code by score
        score_cell = ws.cell(row=row, column=11)
        if score > 75:
            score_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
        elif score > 60:
            score_cell.fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
    
    def _adjust_column_widths(self, ws):
        """Auto-adjust column widths based on content."""
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            
            for cell in column:
                try:
                    if cell.value:
                        max_length = max(max_length, len(str(cell.value)))
                except:
                    pass
            
            adjusted_width = min(max_length + 2, 50)  # Cap at 50
            ws.column_dimensions[column_letter].width = adjusted_width
