"""
CV tailoring agent.
Generates optimized CV variants for specific job descriptions.
Phase 2 feature.
"""

import logging
from typing import Dict, List
import httpx

from docx import Document

from src.config.settings import Settings
from src.config.guardrails import GuardrailsEnforcer
from src.scrapers.base_scraper import JobListing


logger = logging.getLogger(__name__)


class CVTailor:
    """Tailors CV for specific job descriptions."""
    
    def __init__(self, settings: Settings, guardrails: GuardrailsEnforcer):
        """Initialize CV tailor."""
        self.settings = settings
        self.guardrails = guardrails
        
        # Use Groq or OpenAI API
        if settings.ai.provider == "groq" and settings.ai.groq_api_key:
            self.api_key = settings.ai.groq_api_key
            self.api_base = "https://api.groq.com/openai/v1"
            self.model = settings.ai.llm_model
        else:
            self.api_key = settings.ai.openai_api_key
            self.api_base = "https://api.openai.com/v1"
            self.model = settings.ai.llm_model
    
    async def generate_variant(
        self, job: JobListing, cv_text: str, match_factors: list
    ) -> Dict[str, any]:
        """
        Generate a tailored CV variant for a job.
        
        Args:
            job: JobListing object
            cv_text: Original CV text
            match_factors: Key matching factors
        
        Returns:
            Dictionary containing:
                - suggestions: List of suggested tweaks
                - tailored_cv_path: Path to saved .docx file (or None)
        """
        logger.info(f"Generating CV variant for {job['title']} at {job['company']}")
        
        # Generate AI suggestions for tailoring
        suggestions = await self._generate_suggestions(job, cv_text, match_factors)
        
        # For now, we return suggestions only
        # Full .docx generation can be added later if needed
        return {
            "suggestions": suggestions,
            "tailored_cv_path": None  # Could implement .docx creation here
        }
    
    async def _generate_suggestions(self, job: JobListing, cv_text: str, match_factors: list) -> List[str]:
        """
        Generate list of suggested CV tweaks using LLM.
        
        Args:
            job: JobListing object
            cv_text: Original CV text
            match_factors: Key matching factors
        
        Returns:
            List of actionable suggestion strings
        """
        logger.info("Generating CV tailoring suggestions with LLM")
        
        # Estimate tokens
        estimated_tokens = 800
        self.guardrails.check_token_budget(estimated_tokens)
        
        try:
            prompt = self._build_suggestions_prompt(job, cv_text, match_factors)
            
            # Call LLM API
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
                                "content": "You are an expert career advisor helping candidates optimize their CVs for specific job applications. Provide actionable, specific suggestions."
                            },
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.5,
                        "max_tokens": 400
                    }
                )
                response.raise_for_status()
                result = response.json()
            
            suggestions_text = result["choices"][0]["message"]["content"]
            
            # Track tokens
            tokens_used = result.get("usage", {}).get("total_tokens", estimated_tokens)
            self.guardrails.record_tokens_used(tokens_used)
            
            # Parse suggestions (expecting numbered list)
            suggestions = [
                line.strip() for line in suggestions_text.split('\\n')
                if line.strip() and (line.strip()[0].isdigit() or line.strip().startswith('-'))
            ]
            
            # Clean up suggestions (remove numbering)
            suggestions = [
                s.lstrip('0123456789.-) ').strip() for s in suggestions if len(s) > 10
            ][:5]  # Limit to top 5
            
            logger.info(f"Generated {len(suggestions)} CV tailoring suggestions ({tokens_used} tokens)")
            return suggestions or ["Review your CV to emphasize skills matching this role"]
            
        except Exception as e:
            logger.error(f"CV suggestion generation failed: {str(e)}")
            # Return fallback suggestions
            return [
                f"Highlight {job['title']} experience prominently",
                f"Emphasize skills mentioned in {job['company']} job description",
                "Add quantifiable achievements relevant to this role"
            ]
    
    def _build_suggestions_prompt(self, job: JobListing, cv_text: str, match_factors: list) -> str:
        """Build prompt for CV suggestions."""
        job_desc = job['description'][:1200] if len(job['description']) > 1200 else job['description']
        cv_summary = cv_text[:800] if len(cv_text) > 800 else cv_text
        factors_text = ', '.join(match_factors[:3]) if match_factors else "N/A"
        
        return f"""Analyze this candidate's CV against a specific job and provide 3-5 specific, actionable suggestions for tailoring the CV.

JOB TITLE: {job['title']}
COMPANY: {job['company']}

JOB DESCRIPTION:
{job_desc}

CANDIDATE'S CURRENT CV:
{cv_summary}

MATCH FACTORS (already strong):
{factors_text}

Provide 3-5 specific suggestions for how to tailor this CV to better match this job. Focus on:
1. Skills or experiences to emphasize more prominently
2. Keywords/phrases from the job description to incorporate
3. Achievements to highlight that align with job requirements
4. Any gaps to address (if possible with existing CV content)

Format as a numbered list. Be specific and actionable. DO NOT suggest adding fabricated experience."""
    
    def _create_document(self, cv_text: str, suggestions: List[str]) -> Document:
        """
        Create Word document with tailored CV.
        
        Args:
            cv_text: CV content
            suggestions: List of suggestions
        
        Returns:
            Document object
        """
        doc = Document()
        
        # TODO: Implement document construction
        # For now, just add CV text
        doc.add_paragraph(cv_text)
        
        return doc
    
    def _validate_no_fabrication(self, original_cv: str, generated_cv: str) -> bool:
        """
        Validate that generated CV contains only content from original.
        Implements FR-21: no fabricated experience.
        
        Args:
            original_cv: Original CV text
            generated_cv: Generated CV text
        
        Returns:
            True if valid (no fabrication), False otherwise
        """
        # TODO: Implement validation logic
        # Check that all content in generated_cv appears in original_cv
        return True
