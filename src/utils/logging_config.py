"""
Structured logging configuration using structlog.
Implements PII masking and JSON-formatted logs per §5 & §6.3 of PRD.
"""

import logging
import re
import sys
from pathlib import Path

import structlog


def mask_pii(_, __, event_dict):
    """
    Mask PII in log messages (email addresses, API keys).
    
    Processor for structlog that redacts sensitive information.
    """
    if "event" in event_dict:
        event = event_dict["event"]
        
        # Mask email addresses
        event = re.sub(
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            '[EMAIL_REDACTED]',
            event
        )
        
        # Mask API keys (common patterns)
        event = re.sub(
            r'(api[_-]?key[_-]?[:=]\s*)["\']?[A-Za-z0-9-_]{20,}["\']?',
            r'\1[API_KEY_REDACTED]',
            event,
            flags=re.IGNORECASE
        )
        
        event_dict["event"] = event
    
    return event_dict


def setup_logging(log_level: str = "INFO", logs_dir: Path = None):
    """
    Configure structured logging for the application.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        logs_dir: Directory to store log files (optional)
    """
    if logs_dir is None:
        logs_dir = Path(__file__).parent.parent.parent / "logs"
    
    logs_dir.mkdir(parents=True, exist_ok=True)
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            mask_pii,  # PII masking processor
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer()
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    # Configure standard logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level.upper()),
    )
    
    # Add file handler for persistent logs
    from datetime import datetime
    log_file = logs_dir / f"autoapply_{datetime.now().strftime('%Y%m%d')}.log"
    
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.DEBUG)  # Always log DEBUG to file
    file_handler.setFormatter(logging.Formatter("%(message)s"))
    
    logging.getLogger().addHandler(file_handler)
    
    logger = structlog.get_logger()
    logger.info(
        "Logging configured",
        log_level=log_level,
        log_file=str(log_file)
    )
