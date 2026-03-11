"""
LangChain tool for document generation (CV + cover letters).
Wraps the generation engine as an agent-callable tool.
"""

import logging
from typing import List, Dict
from langchain.tools import tool

from src.generation.cover_letter_generator import CoverLetterGenerator
from src.generation.cv_tailor import CVTailor
from src.config.settings import Settings

logger = logging.getLogger(__name__)


@tool
async def generate_documents_tool(
    matched_jobs: List[Dict],
    cv_path: str = "sample_cv.txt",
    generate_for_high_confidence_only: bool = True
) -> List[Dict]:
    """
    Generate tailored cover letters and CVs for matched jobs using AI.
    
    For each high-confidence job match (score > 75), this tool:
    1. Generates a personalized cover letter using GPT-4o
    2. Creates a tailored CV highlighting relevant experience
    3. Saves documents to output/ directory
    
    Args:
        matched_jobs: List of jobs with match_score from matching tool
        cv_path: Path to base CV template (default: "sample_cv.txt")
        generate_for_high_confidence_only: Only generate for score > 75 (default: True)
    
    Returns:
        List of jobs enriched with:
        - cover_letter_path (str): Path to generated cover letter
        - cv_path (str): Path to tailored CV
        - generation_status (str): "success" or "failed"
    """
    try:
        settings = Settings()
        from src.config.guardrails import GuardrailsEnforcer
        guardrails = GuardrailsEnforcer(settings)
        
        cover_letter_gen = CoverLetterGenerator(settings, guardrails)
        cv_tailor = CVTailor(settings, guardrails)
        
        # Load base CV
        with open(cv_path, 'r', encoding='utf-8') as f:
            cv_text = f.read()
        
        # Filter jobs based on confidence threshold
        jobs_to_process = matched_jobs
        if generate_for_high_confidence_only:
            jobs_to_process = [j for j in matched_jobs if j.get("match_score", 0) > 75]
            logger.info(f"Generating documents for {len(jobs_to_process)} high-confidence jobs (score > 75)")
        else:
            logger.info(f"Generating documents for all {len(jobs_to_process)} matched jobs")
        
        enriched_jobs = []
        success_count = 0
        
        # Generate documents for each qualifying job
        for job in matched_jobs:
            if job.get("match_score", 0) > 75 or not generate_for_high_confidence_only:
                try:
                    from src.scrapers.base_scraper import JobListing
                    from pathlib import Path
                    
                    # Convert to JobListing if needed
                    if not isinstance(job, JobListing):
                        job_listing = JobListing(**job)
                    else:
                        job_listing = job
                    
                    match_factors = job.get("match_reasons", [])
                    
                    # Generate cover letter
                    cover_letter_text = await cover_letter_gen.generate(
                        job=job_listing,
                        cv_text=cv_text,
                        match_factors=match_factors
                    )
                    
                    # Generate CV tailoring suggestions
                    cv_variant = await cv_tailor.generate_variant(
                        job=job_listing,
                        cv_text=cv_text,
                        match_factors=match_factors
                    )
                    
                    # Save cover letter to file
                    output_dir = Path("output/cover_letters")
                    output_dir.mkdir(parents=True, exist_ok=True)
                    
                    company_safe = job["company"].replace(" ", "_").replace("/", "_")[:30]
                    cover_letter_path = output_dir / f"cover_letter_{company_safe}_{job['job_id']}.txt"
                    
                    with open(cover_letter_path, 'w', encoding='utf-8') as f:
                        f.write(cover_letter_text)
                    
                    # Enrich job with generation info
                    job["generation_status"] = "success"
                    job["cover_letter_path"] = str(cover_letter_path)
                    job["cv_suggestions"] = cv_variant["suggestions"]
                    job["cv_path"] = cv_variant.get("tailored_cv_path")  # None for now
                    
                    success_count += 1
                    logger.info(f"Generated documents for {job['title']} at {job['company']}")
                    
                except Exception as e:
                    logger.error(f"Failed generating documents for {job.get('job_id')}: {str(e)}")
                    job["generation_status"] = "failed"
                    job["generation_error"] = str(e)
                    job["cover_letter_path"] = None
                    job["cv_path"] = None
            else:
                # Job doesn't meet threshold
                job["generation_status"] = "skipped_low_score"
                job["cover_letter_path"] = None
                job["cv_path"] = None
            
            enriched_jobs.append(job)
        
        logger.info(f"Document generation complete: {success_count}/{len(jobs_to_process)} successful")
        
        return enriched_jobs
        
    except Exception as e:
        logger.error(f"Document generation tool failed: {str(e)}")
        return matched_jobs  # Return original jobs if generation fails

