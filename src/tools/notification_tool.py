"""
LangChain tool for email notifications.
Wraps email digest module as an agent-callable tool.
"""

import logging
from typing import List, Dict
from langchain.tools import tool

from src.notification.email_digest import EmailDigest
from src.config.settings import Settings

logger = logging.getLogger(__name__)


@tool
async def send_email_digest_tool(
    run_id: str,
    matched_jobs: List[Dict],
    excel_path: str,
    summary_stats: Dict = None
) -> str:
    """
    Send email digest with job matching results and Excel report.
    
    The email includes:
    - Summary statistics (total jobs, high/medium confidence matches)
    - Top 3 recommended jobs with match scores
    - Excel report attachment
    - Links to all matched job postings
    
    Args:
        run_id: Unique identifier for this run (e.g., "20260226_143022")
        matched_jobs: List of matched jobs to include in digest
        excel_path: Path to Excel report to attach
        summary_stats: Optional dict with custom statistics
    
    Returns:
        Status message: "success" or error description
    """
    try:
        settings = Settings()
        from src.config.guardrails import GuardrailsEnforcer
        guardrails = GuardrailsEnforcer(settings)
        email_sender = EmailDigest(settings, guardrails)
        
        logger.info(f"Sending email digest for run {run_id}")
        
        # Prepare summary statistics
        if summary_stats is None:
            summary_stats = {
                "total_jobs": len(matched_jobs),
                "high_confidence": len([j for j in matched_jobs if j.get("match_score", 0) > 75]),
                "medium_confidence": len([j for j in matched_jobs if 60 <= j.get("match_score", 0) <= 75]),
                "top_score": max([j.get("match_score", 0) for j in matched_jobs]) if matched_jobs else 0
            }
        
        # Convert to expected format
        from src.scrapers.base_scraper import JobListing
        job_listings = []
        scores_dict = {}
        
        for job in matched_jobs:
            # Ensure field name compatibility
            job_data = job.copy() if isinstance(job, dict) else dict(job)
            if 'url' in job_data and 'job_url' not in job_data:
                job_data['job_url'] = job_data.pop('url')
            if 'posted_date' in job_data and 'date_posted' not in job_data:
                job_data['date_posted'] = job_data.pop('posted_date')
            
            if not isinstance(job, JobListing):
                try:
                    job_listings.append(JobListing(**job_data))
                except TypeError as e:
                    logger.warning(f"Skipping job in email due to format error: {str(e)}")
                    continue
            else:
                job_listings.append(job)
            
            job_id = job.get("job_id", str(hash(job.get("job_url", ""))))
            match_score = job.get("match_score", 0)
            match_reasons = job.get("match_reasons", [])
            scores_dict[job_id] = (match_score, match_reasons)
        
        await email_sender.send_digest(
            run_id=run_id,
            jobs=job_listings,
            scores=scores_dict,
            excel_path=excel_path,
            failed_boards=[]
        )
        
        logger.info(f"Email digest sent successfully to {settings.recipient_email}")
        return "success"
        
    except Exception as e:
        logger.error(f"Email sending failed: {str(e)}")
        return f"failed: {str(e)}"
