"""
LangChain tools for AutoApply AI Agent.
Each tool wraps existing functionality as an agent-callable function.
"""

from src.tools.scraper_tools import (
    scrape_reed_tool,
    scrape_linkedin_tool,
    scrape_indeed_tool,
    scrape_totaljobs_tool,
    scrape_all_jobs_tool
)
from src.tools.matching_tool import match_jobs_tool
from src.tools.generation_tools import generate_documents_tool
from src.tools.storage_tools import (
    deduplicate_jobs_tool,
    build_excel_tool,
    upload_to_drive_tool
)
from src.tools.notification_tool import send_email_digest_tool

# Export all tools
ALL_TOOLS = [
    scrape_all_jobs_tool,
    scrape_reed_tool,
    scrape_linkedin_tool,
    scrape_indeed_tool,
    scrape_totaljobs_tool,
    deduplicate_jobs_tool,
    match_jobs_tool,
    generate_documents_tool,
    build_excel_tool,
    upload_to_drive_tool,
    send_email_digest_tool
]

__all__ = [
    'scrape_reed_tool',
    'scrape_linkedin_tool',
    'scrape_indeed_tool',
    'scrape_totaljobs_tool',
    'scrape_all_jobs_tool',
    'deduplicate_jobs_tool',
    'match_jobs_tool',
    'generate_documents_tool',
    'build_excel_tool',
    'upload_to_drive_tool',
    'send_email_digest_tool',
    'ALL_TOOLS'
]
