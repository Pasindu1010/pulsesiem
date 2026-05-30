# modules/auth.py
# ─────────────────────────────────────────────────────────────────
# AUTHENTICATION & SECURITY MODULE
# Provides JWT token generation, validation, and API key checks
# for protecting the SIEM dashboard endpoints.
# ─────────────────────────────────────────────────────────────────

import jwt
import secrets
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify
from modules.config import Config
from modules.logger import get_logger

logger = get_logger(__name__)


class AuthError(Exception):
    """Custom authentication error"""
    pass


def generate_jwt_token(user_id: str, username: str = "admin") -> str:
    """
    Generate a JWT token for API authentication.
    
    Args:
        user_id (str): Unique user identifier
        username (str): Username
    
    Returns:
        str: JWT token
    """
    payload = {
        "user_id": user_id,
        "username": username,
        "iat": datetime.utcnow(),
        "exp": datetime.utcnow() + timedelta(hours=Config.JWT_EXPIRATION_HOURS),
    }
    token = jwt.encode(payload, Config.JWT_SECRET, algorithm=Config.JWT_ALGORITHM)
    logger.info(f"JWT token generated for user: {username}")
    return token


def verify_jwt_token(token: str) -> dict:
    """
    Verify and decode a JWT token.
    
    Args:
        token (str): JWT token
    
    Returns:
        dict: Decoded token payload
    
    Raises:
        AuthError: If token is invalid or expired
    """
    try:
        payload = jwt.decode(token, Config.JWT_SECRET, algorithms=[Config.JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        logger.warning("JWT token expired")
        raise AuthError("Token expired")
    except jwt.InvalidTokenError as e:
        logger.warning(f"Invalid JWT token: {str(e)}")
        raise AuthError(f"Invalid token: {str(e)}")


def verify_api_key(api_key: str) -> bool:
    """
    Verify API key against configured keys.
    
    Args:
        api_key (str): API key to verify
    
    Returns:
        bool: True if valid, False otherwise
    """
    if not api_key:
        return False
    
    is_valid = api_key in Config.API_KEYS
    if is_valid:
        logger.info(f"API key validated: {api_key[:10]}...")
    else:
        logger.warning(f"Invalid API key attempt: {api_key[:10]}...")
    
    return is_valid


def require_auth(f):
    """
    Decorator to require JWT authentication on Flask routes.
    
    Usage:
        @app.route('/protected')
        @require_auth
        def protected_route():
            return {"message": "authenticated"}
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not Config.ENABLE_AUTH:
            return f(*args, **kwargs)
        
        token = None
        
        # Check Authorization header
        if "Authorization" in request.headers:
            auth_header = request.headers["Authorization"]
            try:
                token = auth_header.split(" ")[1]
            except IndexError:
                logger.warning("Malformed Authorization header")
                return jsonify({"error": "Invalid authorization header"}), 401
        
        # Check X-API-Key header
        if not token and "X-API-Key" in request.headers:
            api_key = request.headers["X-API-Key"]
            if verify_api_key(api_key):
                return f(*args, **kwargs)
            else:
                return jsonify({"error": "Invalid API key"}), 401
        
        if not token:
            logger.warning("No authentication token provided")
            return jsonify({"error": "Missing authentication token"}), 401
        
        try:
            verify_jwt_token(token)
            return f(*args, **kwargs)
        except AuthError as e:
            return jsonify({"error": str(e)}), 401
    
    return decorated_function


def require_api_key(f):
    """
    Decorator to require API key authentication on Flask routes.
    
    Usage:
        @app.route('/api/protected')
        @require_api_key
        def protected_route():
            return {"message": "authenticated"}
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not Config.API_KEY_ENABLED:
            return f(*args, **kwargs)
        
        api_key = request.headers.get("X-API-Key", "")
        
        if not verify_api_key(api_key):
            return jsonify({"error": "Invalid or missing API key"}), 401
        
        return f(*args, **kwargs)
    
    return decorated_function


def generate_api_key() -> str:
    """
    Generate a secure random API key.
    
    Returns:
        str: Generated API key
    """
    api_key = secrets.token_urlsafe(32)
    logger.info("New API key generated")
    return api_key


def extract_user_from_token(token: str) -> dict:
    """
    Extract user information from JWT token.
    
    Args:
        token (str): JWT token
    
    Returns:
        dict: User info from token
    
    Raises:
        AuthError: If token is invalid
    """
    try:
        payload = verify_jwt_token(token)
        return {
            "user_id": payload.get("user_id"),
            "username": payload.get("username"),
            "iat": payload.get("iat"),
        }
    except AuthError:
        raise
