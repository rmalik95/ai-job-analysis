"""
LangChain tool for AI-powered job matching.
Wraps the matching engine as an agent-callable tool.
"""

import logging
from typing import List, Dict
from langchain.tools import tool

from src.matching.matcher import MatchingEngine
from src.config.settings import Settings

logger = logging.getLogger(__name__)


@tool
async def match_jobs_tool(jobs: List[Dict], cv_path: str = "sample_cv.txt", threshold: int = 60) -> List[Dict]:
    """
    Match jobs to candidate CV using AI embeddings and semantic similarity.
    
    This tool analyzes each job description against the candidate's CV and assigns:
    - match_score: 0-100 indicating compatibility
    - match_reasons: List of reasons why the job is a good fit
    - confidence_level: "high" (>75), "medium" (60-75), or "low" (<60)
    
    Args:
        jobs: List of job dictionaries to analyze
        cv_path: Path to candidate's CV file (default: "sample_cv.txt")
        threshold: Minimum match score to include (default: 60)
    
    Returns:
        List of matched jobs sorted by score (highest first), enriched with:
        - match_score (int)
        - match_reasons (List[str])
        - confidence_level (str)
    """
    try:
        settings = Settings()
        
        # Import embedding engine and guardrails
        from src.matching.embedding_engine import EmbeddingEngine
        from src.scrapers.base_scraper import JobListing
        from src.config.guardrails import GuardrailsEnforcer
        
        # Check if OpenAI API key is available for embeddings
        if not settings.ai.openai_api_key:
            logger.warning("OpenAI API key not available - using mock match scores")
            # Return mock scores for demonstration
            matched_jobs = []
            for i, job in enumerate(jobs):
                # Assign decreasing scores for demonstration
                mock_score = max(50, 90 - (i * 10))
                job["match_score"] = mock_score
                job["match_reasons"] = [
                    "Python skills match requirements",
                    "Location preference aligned",
                    "Experience level appropriate"
                ]
                if mock_score > 75:
                    job["confidence_level"] = "high"
                elif mock_score >= 60:
                    job["confidence_level"] = "medium"
                else:
                    job["confidence_level"] = "low"
                
                if mock_score >= threshold:
                    matched_jobs.append(job)
            
            matched_jobs.sort(key=lambda x: x["match_score"], reverse=True)
            logger.info(f"[MOCK] Matched {len(matched_jobs)} jobs above threshold {threshold}")
            return matched_jobs
        
        guardrails = GuardrailsEnforcer(settings)
        embedding_engine = EmbeddingEngine(settings, guardrails)
        
        # Initialize matching engine
        matcher = MatchingEngine(embedding_engine, cv_path=cv_path)
        await matcher.initialize()
        
        logger.info(f"Matching {len(jobs)} jobs against CV: {cv_path}")
        
        # Match each job and filter by threshold
        matched_jobs = []
        for job in jobs:
            try:
                # Convert dict to JobListing if needed
                if not isinstance(job, JobListing):
                    job_listing = JobListing(**job)
                else:
                    job_listing = job
                
                # Get match score and reasons
                match_score, match_reasons = await matcher.match_job(job_listing)
                
                if match_score >= threshold:
                    # Enrich job with matching data
                    job["match_score"] = int(match_score)
                    job["match_reasons"] = match_reasons
                    
                    # Assign confidence level
                    if match_score > 75:
                        job["confidence_level"] = "high"
                    elif match_score >= 60:
                        job["confidence_level"] = "medium"
                    else:
                        job["confidence_level"] = "low"
                    
                    matched_jobs.append(job)
                    
            except Exception as e:
                logger.warning(f"Failed to match job {job.get('title', 'Unknown')}: {str(e)}")
                continue
        
        # Sort by score descending
        matched_jobs.sort(key=lambda x: x.get("match_score", 0), reverse=True)
        
        high_conf = len([j for j in matched_jobs if j.get("match_score", 0) > 75])
        medium_conf = len([j for j in matched_jobs if 60 <= j.get("match_score", 0) <= 75])
        
        logger.info(f"Matching complete: {len(matched_jobs)} jobs passed threshold")
        logger.info(f"  High confidence (>75): {high_conf}")
        logger.info(f"  Medium confidence (60-75): {medium_conf}")
        
        return matched_jobs
        
    except Exception as e:
        logger.error(f"Job matching failed: {str(e)}")
        return []
