# modules/health.py
# ─────────────────────────────────────────────────────────────────
# HEALTH CHECK MODULE
# Provides system health monitoring, diagnostics, and status checks
# for production readiness and troubleshooting.
# ─────────────────────────────────────────────────────────────────

import os
import sqlite3
import psutil
from datetime import datetime
from modules.logger import get_logger
from modules.config import Config

logger = get_logger(__name__)


class HealthChecker:
    """Monitors and reports system health"""
    
    def __init__(self):
        """Initialize health checker"""
        self.startup_time = datetime.now()
    
    def check_database(self) -> dict:
        """
        Check database health and connectivity.
        
        Returns:
            dict: Database health status
        """
        health = {
            "status": "unknown",
            "path": Config.DATABASE_PATH,
            "file_exists": False,
            "is_readable": False,
            "is_writable": False,
            "size_mb": 0,
            "tables": 0,
            "alerts_count": 0,
            "last_modified": None,
        }
        
        try:
            # Check file existence
            if not os.path.exists(Config.DATABASE_PATH):
                health["status"] = "error"
                logger.warning(f"Database file not found: {Config.DATABASE_PATH}")
                return health
            
            health["file_exists"] = True
            
            # Check permissions
            health["is_readable"] = os.access(Config.DATABASE_PATH, os.R_OK)
            health["is_writable"] = os.access(Config.DATABASE_PATH, os.W_OK)
            
            # Check file size
            file_stat = os.stat(Config.DATABASE_PATH)
            health["size_mb"] = file_stat.st_size / (1024 * 1024)
            health["last_modified"] = datetime.fromtimestamp(file_stat.st_mtime).isoformat()
            
            # Try to connect and check tables
            conn = sqlite3.connect(Config.DATABASE_PATH)
            cursor = conn.cursor()
            
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()
            health["tables"] = len(tables)
            
            cursor.execute("SELECT COUNT(*) FROM alerts;")
            health["alerts_count"] = cursor.fetchone()[0]
            
            conn.close()
            
            health["status"] = "healthy" if (health["is_readable"] and health["is_writable"]) else "degraded"
            
        except Exception as e:
            health["status"] = "error"
            logger.error(f"Database health check failed: {str(e)}")
        
        return health
    
    def check_log_files(self) -> dict:
        """
        Check log file health and accessibility.
        
        Returns:
            dict: Log files health status
        """
        health = {
            "status": "healthy",
            "log_file": Config.LOG_FILE,
            "exists": False,
            "is_readable": False,
            "size_mb": 0,
            "backup_dir": Config.DATABASE_BACKUP_DIR,
            "backup_dir_writable": False,
        }
        
        try:
            # Check app log file
            if os.path.exists(Config.LOG_FILE):
                health["exists"] = True
                health["is_readable"] = os.access(Config.LOG_FILE, os.R_OK)
                try:
                    size_mb = os.path.getsize(Config.LOG_FILE) / (1024 * 1024)
                    health["size_mb"] = size_mb
                    if size_mb > 100:
                        logger.warning(f"Log file is large: {size_mb:.2f}MB")
                except Exception:
                    pass
            
            # Check backup directory
            if os.path.exists(Config.DATABASE_BACKUP_DIR):
                health["backup_dir_writable"] = os.access(Config.DATABASE_BACKUP_DIR, os.W_OK)
            else:
                health["status"] = "degraded"
                logger.warning(f"Backup directory does not exist: {Config.DATABASE_BACKUP_DIR}")
            
        except Exception as e:
            health["status"] = "error"
            logger.error(f"Log file health check failed: {str(e)}")
        
        return health
    
    def check_system_resources(self) -> dict:
        """
        Check system resource usage (CPU, memory, disk).
        
        Returns:
            dict: System resource status
        """
        health = {
            "status": "healthy",
            "cpu_percent": 0,
            "memory_percent": 0,
            "memory_available_mb": 0,
            "disk_usage_percent": 0,
        }
        
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            health["cpu_percent"] = cpu_percent
            if cpu_percent > 80:
                health["status"] = "degraded"
                logger.warning(f"High CPU usage: {cpu_percent}%")
            
            # Memory usage
            memory = psutil.virtual_memory()
            health["memory_percent"] = memory.percent
            health["memory_available_mb"] = memory.available / (1024 * 1024)
            if memory.percent > 80:
                health["status"] = "degraded"
                logger.warning(f"High memory usage: {memory.percent}%")
            
            # Disk usage
            disk = psutil.disk_usage("/")
            health["disk_usage_percent"] = disk.percent
            if disk.percent > 90:
                health["status"] = "degraded"
                logger.warning(f"High disk usage: {disk.percent}%")
            
        except Exception as e:
            health["status"] = "error"
            logger.error(f"System resource check failed: {str(e)}")
        
        return health
    
    def check_log_sources(self) -> dict:
        """
        Check availability of configured log sources.
        
        Returns:
            dict: Log sources health status
        """
        health = {
            "status": "healthy",
            "sources": {}
        }
        
        try:
            for source in Config.SIEM_LOG_SOURCES:
                source_health = {
                    "exists": os.path.exists(source),
                    "is_readable": False,
                    "size_mb": 0,
                }
                
                if source_health["exists"]:
                    source_health["is_readable"] = os.access(source, os.R_OK)
                    try:
                        source_health["size_mb"] = os.path.getsize(source) / (1024 * 1024)
                    except Exception:
                        pass
                else:
                    health["status"] = "degraded"
                
                health["sources"][source] = source_health
        
        except Exception as e:
            health["status"] = "error"
            logger.error(f"Log sources health check failed: {str(e)}")
        
        return health
    
    def get_full_health_report(self) -> dict:
        """
        Get comprehensive system health report.
        
        Returns:
            dict: Full health status
        """
        try:
            db_health = self.check_database()
            log_health = self.check_log_files()
            system_health = self.check_system_resources()
            sources_health = self.check_log_sources()
            
            # Determine overall status
            statuses = [
                db_health["status"],
                log_health["status"],
                system_health["status"],
                sources_health["status"],
            ]
            
            if "error" in statuses:
                overall_status = "error"
            elif "degraded" in statuses:
                overall_status = "degraded"
            else:
                overall_status = "healthy"
            
            return {
                "status": overall_status,
                "timestamp": datetime.now().isoformat(),
                "uptime_seconds": (datetime.now() - self.startup_time).total_seconds(),
                "database": db_health,
                "logs": log_health,
                "system": system_health,
                "log_sources": sources_health,
            }
        except Exception as e:
            logger.error(f"Health report generation failed: {str(e)}", exc_info=True)
            return {
                "status": "error",
                "timestamp": datetime.now().isoformat(),
                "error": str(e),
            }
    
    def diagnose(self) -> str:
        """
        Generate diagnostic report for troubleshooting.
        
        Returns:
            str: Formatted diagnostic report
        """
        report = []
        report.append("=" * 70)
        report.append("SIEM DIAGNOSTIC REPORT")
        report.append("=" * 70)
        report.append(f"Generated: {datetime.now().isoformat()}")
        report.append(f"Uptime: {(datetime.now() - self.startup_time).total_seconds():.0f}s")
        report.append("")
        
        # Configuration
        report.append("CONFIGURATION")
        report.append("-" * 70)
        report.append(f"Environment: {Config.FLASK_ENV}")
        report.append(f"Database: {Config.DATABASE_PATH}")
        report.append(f"Log File: {Config.LOG_FILE}")
        report.append(f"Authentication: {'Enabled' if Config.ENABLE_AUTH else 'Disabled'}")
        report.append("")
        
        # Health checks
        health = self.get_full_health_report()
        report.append("HEALTH STATUS")
        report.append("-" * 70)
        report.append(f"Overall: {health['status'].upper()}")
        report.append(f"Database: {health['database']['status'].upper()} - {health['database']['alerts_count']} alerts")
        report.append(f"Log Files: {health['logs']['status'].upper()}")
        report.append(f"System: {health['system']['status'].upper()} - CPU: {health['system']['cpu_percent']:.1f}%, MEM: {health['system']['memory_percent']:.1f}%")
        report.append("")
        
        report.append("=" * 70)
        
        return "\n".join(report)


# Convenience functions
_health_checker = None


def get_health_checker():
    """Get or create global health checker instance"""
    global _health_checker
    if _health_checker is None:
        _health_checker = HealthChecker()
    return _health_checker


def check_health():
    """Get full health report"""
    return get_health_checker().get_full_health_report()


def get_diagnostics():
    """Get diagnostic report"""
    return get_health_checker().diagnose()
