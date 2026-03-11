"""
Rate limiting and cost control utilities.
Implements token budget tracking and retry logic per §6.4 of PRD.
"""

import asyncio
import logging
from functools import wraps
from typing import Callable, Any


logger = logging.getLogger(__name__)


class RateLimiter:
    """Rate limiter with exponential backoff."""
    
    def __init__(self, max_retries: int = 3, base_delay: float = 1.0):
        """
        Initialize rate limiter.
        
        Args:
            max_retries: Maximum number of retry attempts
            base_delay: Base delay in seconds for exponential backoff
        """
        self.max_retries = max_retries
        self.base_delay = base_delay
    
    async def retry_with_backoff(
        self,
        func: Callable,
        *args,
        **kwargs
    ) -> Any:
        """
        Execute function with exponential backoff retry logic.
        
        Args:
            func: Async function to execute
            *args: Positional arguments for func
            **kwargs: Keyword arguments for func
        
        Returns:
            Result of successful function call
        
        Raises:
            Exception: If all retries are exhausted
        """
        last_exception = None
        
        for attempt in range(self.max_retries):
            try:
                return await func(*args, **kwargs)
            
            except Exception as e:
                last_exception = e
                
                if attempt < self.max_retries - 1:
                    delay = self.base_delay * (2 ** attempt)
                    logger.warning(
                        f"Attempt {attempt + 1}/{self.max_retries} failed, "
                        f"retrying in {delay}s: {str(e)}"
                    )
                    await asyncio.sleep(delay)
                else:
                    logger.error(
                        f"All {self.max_retries} retry attempts exhausted"
                    )
        
        raise last_exception


def with_retry(max_retries: int = 3, base_delay: float = 1.0):
    """
    Decorator for adding retry logic to async functions.
    
    Args:
        max_retries: Maximum number of retry attempts
        base_delay: Base delay for exponential backoff
    
    Example:
        @with_retry(max_retries=3)
        async def fetch_data():
            ...
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            limiter = RateLimiter(max_retries, base_delay)
            return await limiter.retry_with_backoff(func, *args, **kwargs)
        return wrapper
    return decorator


class TokenBudgetTracker:
    """Tracks token usage against budget limits."""
    
    def __init__(self, max_tokens: int):
        """
        Initialize token budget tracker.
        
        Args:
            max_tokens: Maximum tokens allowed per run
        """
        self.max_tokens = max_tokens
        self.tokens_used = 0
    
    def check_budget(self, tokens_to_use: int) -> bool:
        """
        Check if using tokens would exceed budget.
        
        Args:
            tokens_to_use: Number of tokens to check
        
        Returns:
            True if within budget, False otherwise
        """
        return (self.tokens_used + tokens_to_use) <= self.max_tokens
    
    def use_tokens(self, tokens: int):
        """
        Record token usage.
        
        Args:
            tokens: Number of tokens used
        """
        self.tokens_used += tokens
        logger.debug(
            f"Tokens used: {tokens} (Total: {self.tokens_used}/{self.max_tokens})"
        )
    
    def get_remaining(self) -> int:
        """Get remaining token budget."""
        return max(0, self.max_tokens - self.tokens_used)
    
    def reset(self):
        """Reset token counter (for new runs)."""
        self.tokens_used = 0
