"""
Main orchestration module for AutoApply AI Agent.
Now using LangChain agent-based orchestration for intelligent task execution.
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from src.agents.orchestrator import AutoApplyAgent
from src.config.settings import Settings
from src.utils.logging_config import setup_logging


logger = logging.getLogger(__name__)


async def run_scheduled_job():
    """Wrapper for scheduled job execution."""
    setup_logging()
    agent = AutoApplyAgent()
    
    try:
        result = await agent.run_pipeline(
            keywords="Data Scientist",  # Default search keyword
            location="Remote",          # Default location
            cv_path="sample_cv.txt"
        )
        logger.info(f"Scheduled run completed: {result}")
    except Exception as e:
        logger.error(f"Scheduled run failed: {str(e)}", exc_info=True)


def start_scheduler():
    """Start the 8-hour scheduled runs using APScheduler."""
    scheduler = AsyncIOScheduler()
    trigger = CronTrigger(hour="*/8")  # Every 8 hours
    
    scheduler.add_job(
        run_scheduled_job,
        trigger=trigger,
        id="autoapply_pipeline",
        name="AutoApply AI Agent Pipeline",
        misfire_grace_time=3600  # 1 hour grace period
    )
    
    logger.info("Scheduler started - AI agent will run every 8 hours")
    scheduler.start()
    
    return scheduler


async def run_once(keywords: str = "Data Scientist", location: str = "Remote"):
    """Execute pipeline once (for testing/manual runs)."""
    setup_logging()
    agent = AutoApplyAgent()
    
    result = await agent.run_pipeline(
        keywords=keywords,
        location=location,
        cv_path="sample_cv.txt"
    )
    
    logger.info("=" * 80)
    logger.info("PIPELINE EXECUTION COMPLETE")
    logger.info("=" * 80)
    logger.info(f"Run ID: {result.get('run_id')}")
    logger.info(f"Status: {result.get('status')}")
    logger.info(f"Tools Used: {result.get('statistics', {}).get('tools_used', [])}")
    logger.info(f"Agent Output:\n{result.get('agent_output')}")
    logger.info("=" * 80)
    
    return result


async def main():
    """Main entry point."""
    import sys
    
    # Parse command line arguments
    if len(sys.argv) > 1:
        if sys.argv[1] == "--schedule":
            # Run in scheduled mode
            setup_logging()
            scheduler = start_scheduler()
            
            # Keep the program running
            try:
                asyncio.Event().wait()
            except (KeyboardInterrupt, SystemExit):
                logger.info("Shutting down scheduler...")
                scheduler.shutdown()
        else:
            print("Usage:")
            print("  python -m src.main              # Run once immediately")
            print("  python -m src.main --schedule   # Start 8-hour scheduler")
    else:
        # Default: run once for development/testing
        await run_once()


if __name__ == "__main__":
    asyncio.run(main())
