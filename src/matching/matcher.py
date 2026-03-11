"""
Job matching engine.
Computes confidence scores using cosine similarity and additional factors.
"""

import logging
from typing import Dict, List, Tuple

import numpy as np

from src.matching.embedding_engine import EmbeddingEngine
from src.scrapers.base_scraper import JobListing


logger = logging.getLogger(__name__)


class MatchingEngine:
    """AI-powered job matching engine."""
    
    def __init__(self, embedding_engine: EmbeddingEngine, cv_path: str):
        """
        Initialize matching engine.
        
        Args:
            embedding_engine: EmbeddingEngine instance
            cv_path: Path to CV file
        """
        self.embedding_engine = embedding_engine
        self.cv_path = cv_path
        self.cv_embeddings: Dict[str, List[float]] = {}
        self.cv_text = ""
    
    async def initialize(self):
        """Load and embed the CV."""
        logger.info(f"Loading CV from {self.cv_path}")
        
        try:
            with open(self.cv_path, "r", encoding="utf-8") as f:
                self.cv_text = f.read()
            
            self.cv_embeddings = await self.embedding_engine.embed_cv(self.cv_text)
            logger.info("CV embeddings generated successfully")
            
        except FileNotFoundError:
            logger.error(f"CV file not found: {self.cv_path}")
            raise
    
    async def match_job(self, job: JobListing) -> Tuple[float, List[str]]:
        """
        Calculate confidence score for a job.
        
        Args:
            job: JobListing to match against CV
        
        Returns:
            Tuple of (confidence_score, match_factors)
            - confidence_score: 0-100 score
            - match_factors: List of top matching factors
        """
        if not self.cv_embeddings:
            await self.initialize()
        
        # Generate embedding for job description
        job_embedding = await self.embedding_engine.embed_job_description(
            job["description"]
        )
        
        # Compute base cosine similarity score
        similarity_score = self._compute_similarity(job_embedding)
        
        # Apply additional factors
        adjusted_score, factors = self._apply_factors(similarity_score, job)
        
        # Normalize to 0-100
        confidence_score = min(100, max(0, adjusted_score * 100))
        
        logger.debug(
            f"Match score for '{job['title']}' at {job['company']}: {confidence_score:.1f}"
        )
        
        return confidence_score, factors
    
    def _compute_similarity(self, job_embedding: List[float]) -> float:
        """
        Compute cosine similarity between CV and job embeddings.
        
        Args:
            job_embedding: Job description embedding vector
        
        Returns:
            Similarity score (0-1)
        """
        # Use the full CV embedding for now
        cv_vector = np.array(self.cv_embeddings["full_cv"])
        job_vector = np.array(job_embedding)
        
        # Cosine similarity
        similarity = np.dot(cv_vector, job_vector) / (
            np.linalg.norm(cv_vector) * np.linalg.norm(job_vector)
        )
        
        return float(similarity)
    
    def _apply_factors(
        self, base_score: float, job: JobListing
    ) -> Tuple[float, List[str]]:
        """
        Apply additional matching factors beyond semantic similarity.
        
        Args:
            base_score: Base cosine similarity score (0-1)
            job: JobListing object
        
        Returns:
            Tuple of (adjusted_score, match_factors)
        """
        factors = []
        adjustment = 0.0
        
        # TODO: Implement additional factors:
        # - Skill overlap analysis
        # - Seniority alignment
        # - Domain relevance
        # - Location match
        # - Salary range alignment
        
        # For now, return base score with placeholder factors
        if base_score > 0.8:
            factors.append("High semantic similarity")
        if base_score > 0.6:
            factors.append("Good skill alignment")
        if base_score > 0.4:
            factors.append("Domain match")
        
        adjusted_score = base_score + adjustment
        
        return adjusted_score, factors[:3]  # Return top 3 factors
