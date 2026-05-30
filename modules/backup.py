# modules/backup.py
# ─────────────────────────────────────────────────────────────────
# DATABASE BACKUP MODULE
# Provides backup, restore, and retention management for the SQLite
# database to ensure data safety and recovery options.
# ─────────────────────────────────────────────────────────────────

import os
import shutil
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from modules.logger import get_logger
from modules.config import Config

logger = get_logger(__name__)


class BackupManager:
    """Manages database backups and restoration"""
    
    def __init__(self, db_path: str = None, backup_dir: str = None):
        """
        Initialize backup manager.
        
        Args:
            db_path (str): Path to database file
            backup_dir (str): Directory to store backups
        """
        self.db_path = db_path or Config.DATABASE_PATH
        self.backup_dir = backup_dir or Config.DATABASE_BACKUP_DIR
        
        # Create backup directory if it doesn't exist
        Path(self.backup_dir).mkdir(parents=True, exist_ok=True)
        logger.info(f"Backup manager initialized: {self.backup_dir}")
    
    def create_backup(self, suffix: str = None) -> str:
        """
        Create a backup of the database.
        
        Args:
            suffix (str): Optional suffix for backup filename
        
        Returns:
            str: Path to backup file
        
        Raises:
            FileNotFoundError: If database file not found
            Exception: If backup fails
        """
        if not os.path.exists(self.db_path):
            logger.error(f"Database file not found: {self.db_path}")
            raise FileNotFoundError(f"Database file not found: {self.db_path}")
        
        try:
            # Generate backup filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"siem_{timestamp}"
            if suffix:
                filename += f"_{suffix}"
            filename += ".db"
            
            backup_path = os.path.join(self.backup_dir, filename)
            
            # Copy database file
            shutil.copy2(self.db_path, backup_path)
            
            file_size = os.path.getsize(backup_path)
            logger.info(f"Database backup created: {backup_path} ({file_size} bytes)")
            
            return backup_path
        except Exception as e:
            logger.error(f"Backup failed: {str(e)}", exc_info=True)
            raise
    
    def restore_backup(self, backup_path: str) -> bool:
        """
        Restore database from backup.
        
        Args:
            backup_path (str): Path to backup file
        
        Returns:
            bool: True if successful
        
        Raises:
            FileNotFoundError: If backup file not found
            Exception: If restore fails
        """
        if not os.path.exists(backup_path):
            logger.error(f"Backup file not found: {backup_path}")
            raise FileNotFoundError(f"Backup file not found: {backup_path}")
        
        try:
            # Create backup of current database before restore
            if os.path.exists(self.db_path):
                self.create_backup(suffix="pre_restore")
            
            # Restore from backup
            shutil.copy2(backup_path, self.db_path)
            logger.info(f"Database restored from: {backup_path}")
            
            return True
        except Exception as e:
            logger.error(f"Restore failed: {str(e)}", exc_info=True)
            raise
    
    def list_backups(self) -> list:
        """
        List all available backups.
        
        Returns:
            list: List of backup file paths, sorted by date (newest first)
        """
        try:
            backups = []
            for file in os.listdir(self.backup_dir):
                if file.endswith(".db"):
                    file_path = os.path.join(self.backup_dir, file)
                    file_stat = os.stat(file_path)
                    backups.append({
                        "path": file_path,
                        "name": file,
                        "size": file_stat.st_size,
                        "created": datetime.fromtimestamp(file_stat.st_mtime),
                    })
            
            # Sort by creation date (newest first)
            backups.sort(key=lambda x: x["created"], reverse=True)
            return backups
        except Exception as e:
            logger.error(f"Error listing backups: {str(e)}")
            return []
    
    def cleanup_old_backups(self, keep_days: int = 30, keep_count: int = 10) -> int:
        """
        Remove backups older than specified days or keep only most recent backups.
        
        Args:
            keep_days (int): Keep backups from last N days
            keep_count (int): Keep at least N most recent backups
        
        Returns:
            int: Number of backups deleted
        """
        try:
            backups = self.list_backups()
            if not backups:
                return 0
            
            cutoff_date = datetime.now() - timedelta(days=keep_days)
            deleted_count = 0
            
            for i, backup in enumerate(backups):
                # Keep at least keep_count backups
                if i < keep_count:
                    continue
                
                # Delete if older than cutoff date
                if backup["created"] < cutoff_date:
                    try:
                        os.remove(backup["path"])
                        logger.info(f"Deleted old backup: {backup['name']}")
                        deleted_count += 1
                    except Exception as e:
                        logger.warning(f"Failed to delete backup {backup['name']}: {str(e)}")
            
            if deleted_count > 0:
                logger.info(f"Cleanup: Removed {deleted_count} old backups")
            
            return deleted_count
        except Exception as e:
            logger.error(f"Backup cleanup failed: {str(e)}")
            return 0
    
    def verify_backup(self, backup_path: str) -> bool:
        """
        Verify backup file integrity by checking if it's a valid SQLite database.
        
        Args:
            backup_path (str): Path to backup file
        
        Returns:
            bool: True if backup is valid
        """
        try:
            conn = sqlite3.connect(backup_path)
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()
            conn.close()
            
            is_valid = len(tables) > 0
            logger.info(f"Backup verification {'passed' if is_valid else 'failed'}: {backup_path}")
            
            return is_valid
        except Exception as e:
            logger.error(f"Backup verification failed: {str(e)}")
            return False
    
    def export_alerts_csv(self, output_path: str = None) -> str:
        """
        Export alerts from database to CSV file.
        
        Args:
            output_path (str): Optional custom output path
        
        Returns:
            str: Path to exported CSV file
        """
        import csv
        from modules import database as db
        
        try:
            if not output_path:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_path = os.path.join(self.backup_dir, f"alerts_export_{timestamp}.csv")
            
            alerts = db.get_alerts()
            
            if not alerts:
                logger.warning("No alerts to export")
                return output_path
            
            # Write CSV
            with open(output_path, "w", newline="", encoding="utf-8") as f:
                if alerts:
                    writer = csv.DictWriter(f, fieldnames=alerts[0].keys())
                    writer.writeheader()
                    writer.writerows(alerts)
            
            file_size = os.path.getsize(output_path)
            logger.info(f"Alerts exported to CSV: {output_path} ({file_size} bytes, {len(alerts)} alerts)")
            
            return output_path
        except Exception as e:
            logger.error(f"CSV export failed: {str(e)}", exc_info=True)
            raise


# Convenience functions
def create_backup():
    """Create a database backup"""
    manager = BackupManager()
    return manager.create_backup()


def restore_backup(backup_path):
    """Restore database from backup"""
    manager = BackupManager()
    return manager.restore_backup(backup_path)


def list_backups():
    """List all available backups"""
    manager = BackupManager()
    return manager.list_backups()


def cleanup_old_backups(keep_days=30, keep_count=10):
    """Clean up old backups"""
    manager = BackupManager()
    return manager.cleanup_old_backups(keep_days, keep_count)
