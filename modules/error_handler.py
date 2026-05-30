# modules/error_handler.py
# ─────────────────────────────────────────────────────────────────
# ERROR HANDLING MODULE
# Provides custom exceptions and error handling utilities for
# consistent error reporting and logging.
# ─────────────────────────────────────────────────────────────────

from flask import jsonify
from modules.logger import get_logger

logger = get_logger(__name__)


class SIEMException(Exception):
    """Base exception for SIEM application"""
    def __init__(self, message: str, code: int = 500):
        self.message = message
        self.code = code
        super().__init__(self.message)


class DatabaseError(SIEMException):
    """Database operation error"""
    def __init__(self, message: str):
        super().__init__(f"Database error: {message}", 500)


class ParserError(SIEMException):
    """Log parsing error"""
    def __init__(self, message: str):
        super().__init__(f"Parser error: {message}", 400)


class RuleEngineError(SIEMException):
    """Rule engine evaluation error"""
    def __init__(self, message: str):
        super().__init__(f"Rule engine error: {message}", 500)


class ConfigError(SIEMException):
    """Configuration error"""
    def __init__(self, message: str):
        super().__init__(f"Configuration error: {message}", 500)


class ValidationError(SIEMException):
    """Input validation error"""
    def __init__(self, message: str):
        super().__init__(f"Validation error: {message}", 400)


class FileNotFoundError(SIEMException):
    """Log file not found error"""
    def __init__(self, file_path: str):
        super().__init__(f"File not found: {file_path}", 404)


def register_error_handlers(app):
    """
    Register error handlers with Flask app.
    
    Args:
        app: Flask application instance
    """
    
    @app.errorhandler(SIEMException)
    def handle_siem_exception(error):
        logger.error(f"{error.__class__.__name__}: {error.message}")
        return jsonify({
            "error": error.message,
            "type": error.__class__.__name__
        }), error.code
    
    @app.errorhandler(404)
    def handle_not_found(error):
        logger.warning(f"404 Not Found: {error}")
        return jsonify({
            "error": "Endpoint not found",
            "type": "NotFound"
        }), 404
    
    @app.errorhandler(405)
    def handle_method_not_allowed(error):
        logger.warning(f"405 Method Not Allowed: {error}")
        return jsonify({
            "error": "Method not allowed",
            "type": "MethodNotAllowed"
        }), 405
    
    @app.errorhandler(500)
    def handle_internal_error(error):
        logger.error(f"500 Internal Server Error: {error}", exc_info=True)
        return jsonify({
            "error": "Internal server error",
            "type": "InternalServerError"
        }), 500


def safe_execute(func, *args, fallback=None, error_class=SIEMException, **kwargs):
    """
    Safely execute a function with error handling.
    
    Args:
        func: Function to execute
        *args: Positional arguments
        fallback: Value to return on error
        error_class: Exception class to raise on error
        **kwargs: Keyword arguments
    
    Returns:
        Function result or fallback
    
    Raises:
        error_class: If function fails
    """
    try:
        return func(*args, **kwargs)
    except Exception as e:
        logger.error(f"Error in {func.__name__}: {str(e)}", exc_info=True)
        if fallback is not None:
            return fallback
        raise error_class(str(e))
