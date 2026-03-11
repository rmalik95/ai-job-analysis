"""
Embedding engine using OpenAI API.
Generates vector embeddings for CV sections and job descriptions.
"""

import logging
from typing import Dict, List, Optional
import hashlib
import json

import httpx
from openai import AsyncOpenAI

from src.config.settings import Settings
from src.config.guardrails import GuardrailsEnforcer


logger = logging.getLogger(__name__)


class EmbeddingEngine:
    """Generates and caches embeddings for text content."""
    
    def __init__(self, settings: Settings, guardrails: GuardrailsEnforcer):
        """Initialize embedding engine."""
        self.settings = settings
        self.guardrails = guardrails
        self.client = AsyncOpenAI(api_key=settings.ai.openai_api_key)
        self.cache: Dict[str, List[float]] = {}
    
    async def embed_cv(self, cv_text: str) -> Dict[str, List[float]]:
        """
        Generate embeddings for CV sections.
        
        Args:
            cv_text: Full CV text
        
        Returns:
            Dictionary mapping section names to embedding vectors
        """
        # TODO: Implement CV chunking logic
        sections = self._chunk_cv(cv_text)
        
        embeddings = {}
        for section_name, section_text in sections.items():
            embeddings[section_name] = await self._get_embedding(section_text)
        
        logger.info(f"Generated embeddings for {len(embeddings)} CV sections")
        return embeddings
    
    async def embed_job_description(self, job_description: str) -> List[float]:
        """
        Generate embedding for a job description.
        
        Args:
            job_description: Full job description text
        
        Returns:
            Embedding vector
        """
        return await self._get_embedding(job_description)
    
    async def _get_embedding(self, text: str) -> List[float]:
        """
        Get embedding for text, using cache if available.
        
        Args:
            text: Text to embed
        
        Returns:
            Embedding vector
        """
        # Generate cache key
        cache_key = self._generate_cache_key(text)
        
        if cache_key in self.cache:
            logger.debug("Cache hit for embedding")
            return self.cache[cache_key]
        
        # Estimate tokens (rough approximation)
        estimated_tokens = len(text.split()) * 1.3
        self.guardrails.check_token_budget(int(estimated_tokens))
        
        try:
            response = await self.client.embeddings.create(
                model=self.settings.ai.embedding_model,
                input=text
            )
            
            embedding = response.data[0].embedding
            
            # Cache the result
            self.cache[cache_key] = embedding
            
            # Track token usage
            tokens_used = response.usage.total_tokens
            self.guardrails.record_tokens_used(tokens_used)
            
            logger.debug(f"Generated embedding ({tokens_used} tokens)")
            return embedding
            
        except Exception as e:
            logger.error(f"Embedding generation failed: {str(e)}")
            raise
    
    def _chunk_cv(self, cv_text: str) -> Dict[str, str]:
        """
        Split CV into sections for granular matching.
        
        Args:
            cv_text: Full CV text
        
        Returns:
            Dictionary mapping section names to section text
        """
        # TODO: Implement intelligent CV chunking
        # For now, return the full CV as a single section
        return {"full_cv": cv_text}
    
    @staticmethod
    def _generate_cache_key(text: str) -> str:
        """Generate cache key from text."""
        return hashlib.sha256(text.encode()).hexdigest()
