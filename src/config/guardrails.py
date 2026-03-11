"""
Security guardrails enforcement.
Implements hard restrictions on agent behavior per §6.2 of PRD.
"""

import logging
from pathlib import Path
from typing import List

from src.config.settings import Settings


logger = logging.getLogger(__name__)


class GuardrailViolationError(Exception):
    """Raised when an agent action violates security guardrails."""
    
    def __init__(self, message: str, violation_type: str, attempted_action: str):
        self.violation_type = violation_type
        self.attempted_action = attempted_action
        super().__init__(message)
        
        # Log all violations
        logger.critical(
            f"GUARDRAIL VIOLATION: {violation_type} | {message} | Action: {attempted_action}",
            extra={
                "violation_type": violation_type,
                "attempted_action": attempted_action
            }
        )


class GuardrailsEnforcer:
    """Enforces security guardrails on agent actions."""
    
    def __init__(self, settings: Settings):
        """Initialize guardrails enforcer."""
        self.settings = settings
        self.email_sends_today = 0
        self.tokens_used_this_run = 0
    
    def validate_email_recipient(self, recipient: str) -> None:
        """
        Validate email recipient against allowed list.
        
        Raises:
            GuardrailViolationError: If recipient is not in allowed list
        """
        if recipient not in self.settings.allowed_email_recipients:
            raise GuardrailViolationError(
                f"Attempted to send email to unauthorized recipient: {recipient}",
                violation_type="UNAUTHORIZED_EMAIL_RECIPIENT",
                attempted_action=f"send_email_to:{recipient}"
            )
    
    def validate_file_access(self, file_path: Path, operation: str = "read") -> None:
        """
        Validate file access is within allowed directories.
        
        Args:
            file_path: Path to file being accessed
            operation: Type of operation (read, write, delete)
        
        Raises:
            GuardrailViolationError: If file is outside allowed directories
        """
        file_path = Path(file_path).resolve()
        
        # Check if path is within any allowed directory
        allowed = any(
            self._is_subpath(file_path, allowed_dir.resolve())
            for allowed_dir in self.settings.allowed_directories
        )
        
        # Special case: CV file is always allowed for reading
        if operation == "read" and str(file_path) == self.settings.cv_path:
            allowed = True
        
        if not allowed:
            raise GuardrailViolationError(
                f"Attempted {operation} access to file outside allowed directories: {file_path}",
                violation_type="UNAUTHORIZED_FILE_ACCESS",
                attempted_action=f"{operation}:{file_path}"
            )
    
    def check_email_quota(self) -> None:
        """
        Check if email quota for today has been exceeded.
        
        Raises:
            GuardrailViolationError: If daily email limit exceeded
        """
        if self.email_sends_today >= self.settings.max_emails_per_day:
            raise GuardrailViolationError(
                f"Daily email quota exceeded: {self.email_sends_today}/{self.settings.max_emails_per_day}",
                violation_type="EMAIL_QUOTA_EXCEEDED",
                attempted_action="send_email"
            )
    
    def check_token_budget(self, tokens_to_use: int) -> None:
        """
        Check if token budget for this run would be exceeded.
        
        Args:
            tokens_to_use: Number of tokens about to be consumed
        
        Raises:
            GuardrailViolationError: If token budget would be exceeded
        """
        if self.tokens_used_this_run + tokens_to_use > self.settings.ai.max_tokens_per_run:
            raise GuardrailViolationError(
                f"Token budget would be exceeded: {self.tokens_used_this_run + tokens_to_use}/{self.settings.ai.max_tokens_per_run}",
                violation_type="TOKEN_BUDGET_EXCEEDED",
                attempted_action=f"use_{tokens_to_use}_tokens"
            )
    
    def record_email_sent(self) -> None:
        """Record that an email was sent (for quota tracking)."""
        self.email_sends_today += 1
        logger.info(f"Email sent. Daily count: {self.email_sends_today}/{self.settings.max_emails_per_day}")
    
    def record_tokens_used(self, tokens: int) -> None:
        """Record tokens used in this run."""
        self.tokens_used_this_run += tokens
        logger.info(f"Tokens used. Run total: {self.tokens_used_this_run}/{self.settings.ai.max_tokens_per_run}")
    
    @staticmethod
    def _is_subpath(path: Path, parent: Path) -> bool:
        """Check if path is a subpath of parent."""
        try:
            path.relative_to(parent)
            return True
        except ValueError:
            return False
    
    def validate_no_auto_submit(self, action: str) -> None:
        """
        Ensure no auto-submission of job applications.
        
        Raises:
            GuardrailViolationError: If action attempts auto-submission
        """
        forbidden_actions = ["submit_application", "auto_apply", "send_application"]
        
        if any(forbidden in action.lower() for forbidden in forbidden_actions):
            raise GuardrailViolationError(
                f"Auto-submission is forbidden: {action}",
                violation_type="AUTO_SUBMIT_FORBIDDEN",
                attempted_action=action
            )
