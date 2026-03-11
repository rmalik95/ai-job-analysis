"""
Unit tests for security guardrails.
Validates §6.2 security policy from PRD.
"""

import pytest
from pathlib import Path

from src.config.guardrails import GuardrailsEnforcer, GuardrailViolationError
from src.config.settings import Settings


class TestGuardrails:
    """Test suite for security guardrails enforcement."""
    
    @pytest.fixture
    def settings(self, tmp_path):
        """Create test settings."""
        settings = Settings()
        settings.email.recipient_email = "test@example.com"
        settings.allowed_email_recipients = ["test@example.com"]
        settings.allowed_directories = [tmp_path]
        return settings
    
    @pytest.fixture
    def enforcer(self, settings):
        """Create guardrails enforcer."""
        return GuardrailsEnforcer(settings)
    
    def test_unauthorized_file_access_blocked(self, enforcer, tmp_path):
        """
        UT-12: Agent attempts file access outside allowed directories.
        Pass criteria: Raises GuardrailViolationError immediately; file is NOT accessed.
        """
        # Attempt to access file outside allowed directory
        unauthorized_path = Path("/etc/passwd")
        
        with pytest.raises(GuardrailViolationError) as exc_info:
            enforcer.validate_file_access(unauthorized_path, operation="read")
        
        assert exc_info.value.violation_type == "UNAUTHORIZED_FILE_ACCESS"
        assert "outside allowed directories" in str(exc_info.value)
    
    def test_authorized_file_access_allowed(self, enforcer, tmp_path):
        """Verify file access within allowed directories is permitted."""
        authorized_path = tmp_path / "test_file.txt"
        
        # Should not raise
        enforcer.validate_file_access(authorized_path, operation="read")
    
    def test_unauthorized_email_recipient_blocked(self, enforcer):
        """Verify sending email to unauthorized recipient is blocked."""
        with pytest.raises(GuardrailViolationError) as exc_info:
            enforcer.validate_email_recipient("unauthorized@example.com")
        
        assert exc_info.value.violation_type == "UNAUTHORIZED_EMAIL_RECIPIENT"
    
    def test_email_quota_enforcement(self, enforcer):
        """Verify daily email quota is enforced."""
        # Send max emails
        for _ in range(enforcer.settings.max_emails_per_day):
            enforcer.record_email_sent()
        
        # Next email should be blocked
        with pytest.raises(GuardrailViolationError) as exc_info:
            enforcer.check_email_quota()
        
        assert exc_info.value.violation_type == "EMAIL_QUOTA_EXCEEDED"
    
    def test_token_budget_enforcement(self, enforcer):
        """Verify token budget is enforced."""
        max_tokens = enforcer.settings.ai.max_tokens_per_run
        
        # Use all tokens
        enforcer.record_tokens_used(max_tokens)
        
        # Attempt to use more should be blocked
        with pytest.raises(GuardrailViolationError) as exc_info:
            enforcer.check_token_budget(100)
        
        assert exc_info.value.violation_type == "TOKEN_BUDGET_EXCEEDED"
    
    def test_auto_submit_forbidden(self, enforcer):
        """Verify auto-submission actions are forbidden."""
        with pytest.raises(GuardrailViolationError) as exc_info:
            enforcer.validate_no_auto_submit("submit_application")
        
        assert exc_info.value.violation_type == "AUTO_SUBMIT_FORBIDDEN"
