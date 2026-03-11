"""
Cover letter generation using LLM.
Phase 2 feature.
"""

import logging
from pathlib import Path
from typing import Dict

from jinja2 import Environment, FileSystemLoader
import httpx

from src.config.settings import Settings
from src.config.guardrails import GuardrailsEnforcer
from src.scrapers.base_scraper import JobListing


logger = logging.getLogger(__name__)


class CoverLetterGenerator:
    """Generates tailored cover letters using LLM."""
    
    def __init__(self, settings: Settings, guardrails: GuardrailsEnforcer):
        """Initialize cover letter generator."""
        self.settings = settings
        self.guardrails = guardrails
        
        # Use Groq API (compatible with OpenAI client format)
        if settings.ai.provider == "groq" and settings.ai.groq_api_key:
            self.api_key = settings.ai.groq_api_key
            self.api_base = "https://api.groq.com/openai/v1"
            self.model = settings.ai.llm_model
        else:
            # Fallback to OpenAI if configured
            self.api_key = settings.ai.openai_api_key
            self.api_base = "https://api.openai.com/v1"
            self.model = settings.ai.llm_model
        
        # Load Jinja2 template
        template_path = settings.project_root / "config"
        self.jinja_env = Environment(loader=FileSystemLoader(template_path))
    
    async def generate(
        self, job: JobListing, cv_text: str, match_factors: list
    ) -> str:
        """
        Generate a tailored cover letter for a job.
        
        Args:
            job: JobListing object
            cv_text: User's CV text
            match_factors: Key matching factors from scoring
        
        Returns:
            Cover letter text
        """
        logger.info(f"Generating cover letter for {job['title']} at {job['company']}")
        
        # Estimate tokens for this generation
        estimated_tokens = 1000  # Rough estimate
        self.guardrails.check_token_budget(estimated_tokens)
        
        try:
            prompt = self._build_prompt(job, cv_text, match_factors)
            
            # Call LLM API (works with both Groq and OpenAI)
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    f"{self.api_base}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.model,
                        "messages": [
                            {
                                "role": "system",
                                "content": "You are an expert career advisor writing tailored cover letters. Write concise, professional, and personalized cover letters."
                            },
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.7,
                        "max_tokens": 600
                    }
                )
                response.raise_for_status()
                result = response.json()
            
            cover_letter = result["choices"][0]["message"]["content"]
            
            # Track token usage
            tokens_used = result.get("usage", {}).get("total_tokens", estimated_tokens)
            self.guardrails.record_tokens_used(tokens_used)
            
            logger.info(f"Generated cover letter ({tokens_used} tokens)")
            return cover_letter
            
        except Exception as e:
            logger.error(f"Cover letter generation failed: {str(e)}")
            raise
    
    def _build_prompt(self, job: JobListing, cv_text: str, match_factors: list) -> str:
        """Build LLM prompt for cover letter generation."""
        # Truncate to save tokens
        job_desc = job['description'][:1500] if len(job['description']) > 1500 else job['description']
        cv_summary = cv_text[:800] if len(cv_text) > 800 else cv_text
        factors_text = ', '.join(match_factors[:5]) if match_factors else "N/A"
        
        return f"""Write a professional cover letter for this job application.

JOB DETAILS:
- Title: {job['title']}
- Company: {job['company']}
- Location: {job['location']}

JOB DESCRIPTION:
{job_desc}

KEY MATCHING FACTORS:
{factors_text}

CANDIDATE'S CV:
{cv_summary}

REQUIREMENTS:
- Address it to the hiring manager at {job['company']}
- Personalize with the exact role title: "{job['title']}"
- Highlight 2-3 relevant skills/experiences from the CV that match the job
- Keep it concise (200-300 words)
- Professional and enthusiastic tone
- End with a clear call-to-action
- CRITICAL: Use ONLY information from the CV provided - DO NOT fabricate any experience, skills, or qualifications

Generate the cover letter now:"""
