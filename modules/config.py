# modules/config.py
# ─────────────────────────────────────────────────────────────────
# CONFIGURATION MANAGEMENT MODULE
# Centralized configuration from environment variables, config file,
# and defaults. Supports secrets management and validation.
# ─────────────────────────────────────────────────────────────────

import os
import json
from pathlib import Path
from typing import Any, Optional


class Config:
    """Application configuration manager"""

    # ─── FLASK SETTINGS ───────────────────────────────────────────
    FLASK_ENV = os.getenv("FLASK_ENV", "production")
    FLASK_DEBUG = os.getenv("FLASK_DEBUG", "False").lower() == "true"
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
    
    # ─── SECURITY SETTINGS ────────────────────────────────────────
    ENABLE_AUTH = os.getenv("ENABLE_AUTH", "True").lower() == "true"
    API_KEY_ENABLED = os.getenv("API_KEY_ENABLED", "True").lower() == "true"
    API_KEYS = os.getenv("API_KEYS", "").split(",") if os.getenv("API_KEYS") else []
    JWT_SECRET = os.getenv("JWT_SECRET", SECRET_KEY)
    JWT_ALGORITHM = "HS256"
    JWT_EXPIRATION_HOURS = int(os.getenv("JWT_EXPIRATION_HOURS", "24"))
    CORS_ALLOWED_ORIGINS = os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:5000").split(",")
    
    # ─── LOG SETTINGS ─────────────────────────────────────────────
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE = os.getenv("LOG_FILE", "logs/siem.log")
    
    # ─── LOG SOURCE SETTINGS ──────────────────────────────────────
    DEFAULT_LOG_FILE = os.path.join("data", "sample_logs.txt")
    SIEM_LOG_FILE = os.getenv("SIEM_LOG_FILE", DEFAULT_LOG_FILE)
    SIEM_LOG_SOURCES = [
        p.strip()
        for p in os.getenv("SIEM_LOG_SOURCES", "").split(",")
        if p.strip()
    ] or [SIEM_LOG_FILE]
    
    # ─── DATABASE SETTINGS ────────────────────────────────────────
    DATABASE_PATH = os.getenv("DATABASE_PATH", "instance/siem.db")
    DATABASE_BACKUP_DIR = os.getenv("DATABASE_BACKUP_DIR", "backups")
    DATABASE_AUTO_BACKUP = os.getenv("DATABASE_AUTO_BACKUP", "True").lower() == "true"
    
    # ─── MONITORING SETTINGS ──────────────────────────────────────
    MONITOR_ENABLED = os.getenv("MONITOR_ENABLED", "True").lower() == "true"
    MONITOR_INTERVAL = int(os.getenv("MONITOR_INTERVAL", "5"))
    
    # ─── LABELS FILE (for evaluation) ──────────────────────────────
    LABELS_FILE = os.getenv(
        "SIEM_LABELS_FILE",
        os.path.join("data", "sample_labels.json"),
    )
    
    # ─── PERFORMANCE & LIMITS ─────────────────────────────────────
    MAX_LOG_FILE_SIZE_MB = int(os.getenv("MAX_LOG_FILE_SIZE_MB", "100"))
    MAX_BATCH_PROCESS_LINES = int(os.getenv("MAX_BATCH_PROCESS_LINES", "1000"))
    
    # ─── NOTIFICATION SETTINGS ───────────────────────────────────
    ENABLE_EMAIL_ALERTS = os.getenv("ENABLE_EMAIL_ALERTS", "False").lower() == "true"
    SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
    ALERT_EMAIL_TO = os.getenv("ALERT_EMAIL_TO", "").split(",") if os.getenv("ALERT_EMAIL_TO") else []
    
    # ─── WEBHOOK SETTINGS ─────────────────────────────────────────
    ENABLE_WEBHOOKS = os.getenv("ENABLE_WEBHOOKS", "False").lower() == "true"
    WEBHOOK_URL = os.getenv("WEBHOOK_URL", "")
    
    @classmethod
    def load_from_file(cls, config_file: str = "config.json") -> None:
        """
        Load configuration from JSON file (overrides env vars).
        
        Args:
            config_file (str): Path to config file
        """
        if not os.path.exists(config_file):
            return
        
        try:
            with open(config_file, "r") as f:
                config_data = json.load(f)
            
            for key, value in config_data.items():
                if hasattr(cls, key):
                    setattr(cls, key, value)
        except Exception as e:
            print(f"Warning: Could not load config file {config_file}: {e}")
    
    @classmethod
    def validate(cls) -> list:
        """
        Validate configuration settings.
        
        Returns:
            list: List of validation errors (empty if valid)
        """
        errors = []
        
        if cls.FLASK_ENV not in ["development", "production", "testing"]:
            errors.append(f"Invalid FLASK_ENV: {cls.FLASK_ENV}")
        
        if cls.ENABLE_AUTH and not cls.SECRET_KEY:
            errors.append("SECRET_KEY must be set when ENABLE_AUTH is True")
        
        if cls.ENABLE_EMAIL_ALERTS and not all([cls.SMTP_SERVER, cls.SMTP_USERNAME, cls.ALERT_EMAIL_TO]):
            errors.append("Email settings incomplete: SMTP_SERVER, SMTP_USERNAME, and ALERT_EMAIL_TO required")
        
        if cls.ENABLE_WEBHOOKS and not cls.WEBHOOK_URL:
            errors.append("WEBHOOK_URL must be set when ENABLE_WEBHOOKS is True")
        
        return errors
    
    @classmethod
    def get(cls, key: str, default: Any = None) -> Any:
        """
        Get configuration value.
        
        Args:
            key (str): Configuration key
            default (Any): Default value if not found
        
        Returns:
            Any: Configuration value
        """
        return getattr(cls, key, default)
    
    @classmethod
    def to_dict(cls) -> dict:
        """
        Get all configuration as dictionary (excludes sensitive data).
        
        Returns:
            dict: Configuration dictionary
        """
        exclude_keys = ["SECRET_KEY", "JWT_SECRET", "SMTP_PASSWORD", "API_KEYS"]
        return {
            key: getattr(cls, key)
            for key in dir(cls)
            if not key.startswith("_")
            and key.isupper()
            and not callable(getattr(cls, key))
            and key not in exclude_keys
        }


# Create a .env.example file with all available settings
ENV_EXAMPLE = """# PulseSIEM Configuration (.env)
# Copy this to .env and fill in your values

# Flask settings
FLASK_ENV=production
FLASK_DEBUG=False
SECRET_KEY=your-secret-key-here-min-32-chars

# Security
ENABLE_AUTH=True
API_KEY_ENABLED=True
API_KEYS=key1,key2,key3
JWT_SECRET=your-jwt-secret-here
JWT_EXPIRATION_HOURS=24
CORS_ALLOWED_ORIGINS=http://localhost:5000,https://yourdomain.com

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/siem.log

# Log sources
SIEM_LOG_FILE=data/sample_logs.txt
SIEM_LOG_SOURCES=

# Database
DATABASE_PATH=instance/siem.db
DATABASE_BACKUP_DIR=backups
DATABASE_AUTO_BACKUP=True

# Monitoring
MONITOR_ENABLED=True
MONITOR_INTERVAL=5

# Labels for evaluation
SIEM_LABELS_FILE=data/sample_labels.json

# Performance limits
MAX_LOG_FILE_SIZE_MB=100
MAX_BATCH_PROCESS_LINES=1000

# Email alerts
ENABLE_EMAIL_ALERTS=False
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
ALERT_EMAIL_TO=admin@yourbusiness.com

# Webhooks
ENABLE_WEBHOOKS=False
WEBHOOK_URL=https://your-webhook-endpoint.com/alert
"""
