"""
Email digest sender.
Sends summary emails with Excel attachment.
"""

import logging
import smtplib
import ssl
from datetime import datetime
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Dict, List

from src.config.settings import Settings
from src.config.guardrails import GuardrailsEnforcer
from src.scrapers.base_scraper import JobListing


logger = logging.getLogger(__name__)


class EmailDigest:
    """Sends email digests with job search results."""
    
    def __init__(self, settings: Settings, guardrails: GuardrailsEnforcer):
        """Initialize email digest sender."""
        self.settings = settings
        self.guardrails = guardrails
    
    async def send_digest(
        self,
        run_id: str,
        jobs: List[JobListing],
        scores: Dict[str, tuple],
        excel_path: str,
        failed_boards: List[str] = None
    ):
        """
        Send email digest with results summary.
        
        Args:
            run_id: Run identifier
            jobs: List of all jobs found
            scores: Dict mapping job_id to (score, factors)
            excel_path: Path to Excel attachment
            failed_boards: List of job boards that failed to scrape
        """
        failed_boards = failed_boards or []
        
        # Guardrail checks
        recipient = self.settings.email.recipient_email
        self.guardrails.validate_email_recipient(recipient)
        self.guardrails.check_email_quota()
        
        # Don't send if no results (per FR-28)
        if not jobs:
            logger.info("No results to send - skipping email")
            return
        
        # Build email content
        subject = f"AutoApply Run - {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        body = self._build_email_body(run_id, jobs, scores, failed_boards)
        
        # Create message
        message = MIMEMultipart()
        message["From"] = self.settings.email.sender_email
        message["To"] = recipient
        message["Subject"] = subject
        
        message.attach(MIMEText(body, "html"))
        
        # Attach Excel file
        if Path(excel_path).exists():
            with open(excel_path, "rb") as f:
                attachment = MIMEApplication(f.read(), _subtype="xlsx")
                attachment.add_header(
                    "Content-Disposition",
                    "attachment",
                    filename=Path(excel_path).name
                )
                message.attach(attachment)
        
        # Send email
        try:
            context = ssl.create_default_context()
            with smtplib.SMTP(
                self.settings.email.smtp_host,
                self.settings.email.smtp_port
            ) as server:
                server.starttls(context=context)
                server.login(
                    self.settings.email.sender_email,
                    self.settings.email.password
                )
                server.send_message(message)
            
            self.guardrails.record_email_sent()
            logger.info(f"Email digest sent to {recipient}")
            
        except Exception as e:
            logger.error(f"Failed to send email: {str(e)}")
            raise
    
    def _build_email_body(
        self,
        run_id: str,
        jobs: List[JobListing],
        scores: Dict[str, tuple],
        failed_boards: List[str]
    ) -> str:
        """Build HTML email body."""
        
        # Calculate statistics
        total_scraped = len(jobs)
        above_50 = len([j for j in jobs if scores.get(j["job_id"], (0,))[0] > 50])
        above_75 = len([j for j in jobs if scores.get(j["job_id"], (0,))[0] > 75])
        
        # Get top 5 jobs
        top_jobs = sorted(
            [(j, scores.get(j["job_id"], (0, []))) for j in jobs],
            key=lambda x: x[1][0],
            reverse=True
        )[:5]
        
        html = f"""
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; }}
        table {{ border-collapse: collapse; width: 100%; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #366092; color: white; }}
        .summary {{ background-color: #f0f0f0; padding: 15px; margin: 10px 0; }}
        .high-score {{ color: #006100; font-weight: bold; }}
        .warning {{ color: #9C5700; font-weight: bold; }}
    </style>
</head>
<body>
    <h2>AutoApply Agent Run Summary</h2>
    <p><strong>Run ID:</strong> {run_id}</p>
    <p><strong>Run Time:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    
    <div class="summary">
        <h3>Summary Statistics</h3>
        <ul>
            <li>Total Jobs Scraped: <strong>{total_scraped}</strong></li>
            <li>Jobs Above 50% Match: <strong>{above_50}</strong></li>
            <li>Jobs Above 75% Match: <strong class="high-score">{above_75}</strong></li>
            <li>Documents Created: <strong>{above_75 * 2}</strong> ({above_75} cover letters + {above_75} CV variants)</li>
        </ul>
    </div>
"""
        
        # Failed boards warning
        if failed_boards:
            html += f"""
    <div class="warning">
        <p>⚠️ The following job boards failed to scrape:</p>
        <ul>
            {"".join(f"<li>{board}</li>" for board in failed_boards)}
        </ul>
    </div>
"""
        
        # Top 5 jobs table
        if top_jobs:
            html += """
    <h3>Top 5 Highest-Confidence Matches</h3>
    <table>
        <tr>
            <th>Score</th>
            <th>Job Title</th>
            <th>Company</th>
            <th>Location</th>
            <th>Drive Link</th>
        </tr>
"""
            for job, (score, factors) in top_jobs:
                html += f"""
        <tr>
            <td class="{'high-score' if score > 75 else ''}">{score:.1f}%</td>
            <td>{job['title']}</td>
            <td>{job['company']}</td>
            <td>{job['location']}</td>
            <td><a href="{job['job_url']}">View Job</a></td>
        </tr>
"""
            html += """
    </table>
"""
        
        html += """
    <p><strong>Full results are attached as an Excel file.</strong></p>
    <hr>
    <p><em>This is an automated message from AutoApply AI Agent.</em></p>
</body>
</html>
"""
        
        return html
