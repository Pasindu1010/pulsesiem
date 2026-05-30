# modules/logger.py
# ─────────────────────────────────────────────────────────────────
# STRUCTURED LOGGING MODULE
# Provides centralized, production-ready logging with different
# log levels, file rotation, and formatting.
# ─────────────────────────────────────────────────────────────────

import logging
import logging.handlers
import os
from datetime import datetime


def setup_logging(log_level="INFO", log_file="logs/siem.log"):
    """
    Configure centralized logging for the application.
    
    Args:
        log_level (str): Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file (str): Path to log file
    
    Returns:
        logging.Logger: Configured logger instance
    """
    
    # Create logs directory if it doesn't exist
    log_dir = os.path.dirname(log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)
    
    # Create logger
    logger = logging.getLogger("SIEM")
    logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))
    
    # Prevent duplicate handlers
    if logger.handlers:
        return logger
    
    # Format: [TIMESTAMP] [LEVEL] [MODULE] - MESSAGE
    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)-8s] [%(name)s:%(funcName)s:%(lineno)d] - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    
    # Console Handler (always output to console)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File Handler with rotation (max 10MB per file, keep 5 backups)
    try:
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
        )
        file_handler.setLevel(logging.DEBUG)  # File gets all levels
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except Exception as e:
        logger.warning(f"Could not setup file logging: {e}")
    
    return logger


def get_logger(name=None):
    """
    Get or create a logger instance.
    
    Args:
        name (str): Logger name (usually __name__)
    
    Returns:
        logging.Logger: Logger instance
    """
    return logging.getLogger(name or "SIEM")


# Module-level logger
logger = None


def initialize():
    """Initialize the logging system (called at app startup)"""
    global logger
    logger = setup_logging()
    return logger
