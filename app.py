# app.py
# ─────────────────────────────────────────────────────────────────
# SIEM DASHBOARD – FLASK BACKEND
# Entry point for the application.  Wires together the parser,
# rule engine, and database modules, and exposes REST API endpoints
# consumed by the frontend JavaScript.
# ─────────────────────────────────────────────────────────────────

import os
import time
import threading
from flask import Flask, render_template, jsonify, request
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ── Import our custom modules ─────────────────────────────────────
from modules.logger      import setup_logging, get_logger
from modules.config      import Config
from modules.auth        import require_auth, generate_jwt_token, require_api_key
from modules.error_handler import register_error_handlers, SIEMException
from modules.backup      import BackupManager
from modules.health      import get_health_checker
from modules.parser      import parse_log_file, parse_lines
from modules.rule_engine import evaluate_events
from modules import database as db
from modules.evaluator   import (
    compute_detection_metrics,
    capture_resource_metrics,
    build_performance_metrics,
)

# ─────────────────────────────────────────────────────────────────
# FLASK APP SETUP
# ─────────────────────────────────────────────────────────────────

app = Flask(__name__)

# Load configuration and initialize logging
Config.load_from_file("config.json")
config_errors = Config.validate()
if config_errors:
    print("Configuration validation errors:")
    for error in config_errors:
        print(f"  - {error}")

logger = setup_logging(log_level=Config.LOG_LEVEL, log_file=Config.LOG_FILE)
logger.info("=" * 60)
logger.info("PulseSIEM Dashboard - Starting up")
logger.info("=" * 60)
logger.info(f"Environment: {Config.FLASK_ENV}")
logger.info(f"Authentication: {'Enabled' if Config.ENABLE_AUTH else 'Disabled'}")
logger.info(f"Database: {Config.DATABASE_PATH}")

# Register error handlers
register_error_handlers(app)

# Configure Flask app
app.config["SECRET_KEY"] = Config.SECRET_KEY
app.config["JSON_SORT_KEYS"] = False

# Use config values
LOG_FILE = Config.SIEM_LOG_FILE
LOG_SOURCES = Config.SIEM_LOG_SOURCES
EVAL_LABELS_FILE = Config.LABELS_FILE

monitor_state = {
    "enabled": True,
    "interval_seconds": 5,
    "positions": {},
    "last_run": None,
}

last_eval_snapshot = {
    "performance": {},
    "resource": {},
    "detection": {"available": False, "message": "No ingestion run yet."},
}


def _collect_events_from_sources() -> list[dict]:
    """Parse all configured log sources and return one combined event list."""
    events = []
    for source in LOG_SOURCES:
        events.extend(parse_log_file(source))
    return events


def _update_eval_snapshot(start: float, end: float, logs_parsed: int, alerts_found: int):
    """Capture evaluation metrics for objective tracking."""
    detection_alerts = db.get_alerts()
    last_eval_snapshot["performance"] = build_performance_metrics(
        start, end, logs_parsed, alerts_found
    )
    last_eval_snapshot["resource"] = capture_resource_metrics()
    last_eval_snapshot["detection"] = compute_detection_metrics(
        alerts=detection_alerts,
        labels_path=EVAL_LABELS_FILE,
    )


def _ingest_events(replace_existing: bool = True) -> tuple[int, int]:
    """Parse logs, evaluate rules, and store alerts with optional replacement mode."""
    try:
        t0 = time.perf_counter()
        events = _collect_events_from_sources()
        if not events:
            t1 = time.perf_counter()
            _update_eval_snapshot(t0, t1, 0, 0)
            logger.warning("No events parsed from log sources")
            return 0, 0

        logger.info(f"Ingesting {len(events)} events from log sources")
        alerts = evaluate_events(events)
        if replace_existing:
            db.clear_alerts()
            logger.info("Cleared existing alerts from database")
        db.insert_alerts(alerts)
        logger.info(f"Inserted {len(alerts)} alerts into database")

        t1 = time.perf_counter()
        _update_eval_snapshot(t0, t1, len(events), len(alerts))
        logger.info(f"Ingestion complete: {len(events)} events, {len(alerts)} alerts in {t1-t0:.2f}s")
        return len(events), len(alerts)
    except Exception as e:
        logger.error(f"Error during ingestion: {str(e)}", exc_info=True)
        raise SIEMException(f"Ingestion failed: {str(e)}")


def _collect_new_lines(source: str) -> list[str]:
    """Read newly appended lines from a source file since last scan position."""
    if not os.path.exists(source):
        return []

    # First encounter: set cursor to EOF to avoid retroactive flood.
    if source not in monitor_state["positions"]:
        with open(source, "r", encoding="utf-8", errors="ignore") as f:
            f.seek(0, os.SEEK_END)
            monitor_state["positions"][source] = f.tell()
        return []

    with open(source, "r", encoding="utf-8", errors="ignore") as f:
        f.seek(monitor_state["positions"][source])
        lines = f.readlines()
        monitor_state["positions"][source] = f.tell()
    return lines


def _monitor_loop():
    """Background monitor that ingests only newly appended log lines."""
    logger.info(f"Monitor loop started (interval: {monitor_state['interval_seconds']}s)")
    while True:
        time.sleep(monitor_state["interval_seconds"])
        if not monitor_state["enabled"]:
            continue

        try:
            all_new_events = []
            for source in LOG_SOURCES:
                lines = _collect_new_lines(source)
                if lines:
                    all_new_events.extend(parse_lines(lines, source=source))

            if not all_new_events:
                monitor_state["last_run"] = time.strftime("%Y-%m-%d %H:%M:%S")
                continue

            t0 = time.perf_counter()
            alerts = evaluate_events(all_new_events)
            db.insert_alerts(alerts)
            t1 = time.perf_counter()
            _update_eval_snapshot(t0, t1, len(all_new_events), len(alerts))
            monitor_state["last_run"] = time.strftime("%Y-%m-%d %H:%M:%S")
            logger.debug(f"Monitor cycle: {len(all_new_events)} events, {len(alerts)} alerts ({t1-t0:.3f}s)")
        except Exception as e:
            logger.error(f"Error in monitor loop: {str(e)}", exc_info=True)
            continue


# Auto-populate alerts the first time the app starts with an empty DB.
if db.get_stats().get("total_alerts", 0) == 0:
    logs_parsed, alerts_found = _ingest_events()
    print(f"[STARTUP] Auto-ingest complete: logs={logs_parsed}, alerts={alerts_found}")
else:
    now = time.perf_counter()
    existing_alerts = db.get_stats().get("total_alerts", 0)
    _update_eval_snapshot(now, now, 0, existing_alerts)

threading.Thread(target=_monitor_loop, daemon=True).start()

# ─────────────────────────────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────────────────────────────

# ── Health & Status ───────────────────────────────────────────────

@app.route("/health")
def health():
    """
    GET /health
    Health check endpoint (no authentication required).
    """
    return jsonify({
        "status": "healthy",
        "version": "1.0.0",
        "database": "ok" if db.get_stats() else "error",
    }), 200


@app.route("/api/auth/login", methods=["POST"])
def login():
    """
    POST /api/auth/login
    Generate a JWT token for authentication.
    Request body: {"username": "admin", "password": "your_password"}
    
    Note: In production, validate against a user database.
    For now, we accept any credentials for demonstration.
    """
    if not Config.ENABLE_AUTH:
        return jsonify({"error": "Authentication is disabled"}), 403
    
    data = request.get_json(silent=True) or {}
    username = data.get("username", "user")
    
    logger.info(f"Login attempt for user: {username}")
    
    # TODO: In production, validate credentials against a user database
    token = generate_jwt_token(user_id="user_123", username=username)
    
    return jsonify({
        "message": "Login successful",
        "token": token,
        "expires_in": Config.JWT_EXPIRATION_HOURS * 3600,
    }), 200


@app.route("/api/config", methods=["GET"])
@require_auth
def get_config():
    """
    GET /api/config
    Returns non-sensitive configuration values.
    Requires authentication.
    """
    logger.info("Configuration requested")
    return jsonify({
        "environment": Config.FLASK_ENV,
        "auth_enabled": Config.ENABLE_AUTH,
        "api_key_enabled": Config.API_KEY_ENABLED,
        "log_sources": LOG_SOURCES,
        "database_path": Config.DATABASE_PATH,
        "monitor": {
            "enabled": monitor_state["enabled"],
            "interval": monitor_state["interval_seconds"],
        },
    }), 200


@app.route("/api/health", methods=["GET"])
def get_health():
    """
    GET /api/health
    Returns detailed system health report.
    No authentication required for monitoring systems.
    """
    health_checker = get_health_checker()
    health = health_checker.get_full_health_report()
    status_code = 200 if health["status"] == "healthy" else (503 if health["status"] == "error" else 200)
    return jsonify(health), status_code


@app.route("/api/diagnostics", methods=["GET"])
@require_auth
def get_diagnostics():
    """
    GET /api/diagnostics
    Returns detailed diagnostic information for troubleshooting.
    Requires authentication.
    """
    logger.info("Diagnostics requested")
    health_checker = get_health_checker()
    diagnostics = health_checker.diagnose()
    return diagnostics, 200, {"Content-Type": "text/plain"}


@app.route("/api/backup/create", methods=["POST"])
@require_auth
def create_backup():
    """
    POST /api/backup/create
    Create a database backup.
    Requires authentication.
    """
    try:
        logger.info("Backup creation requested")
        backup_manager = BackupManager()
        backup_path = backup_manager.create_backup()
        
        return jsonify({
            "message": "Backup created successfully",
            "path": backup_path,
        }), 201
    except Exception as e:
        logger.error(f"Backup creation failed: {str(e)}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/backup/list", methods=["GET"])
@require_auth
def list_backups():
    """
    GET /api/backup/list
    List all available database backups.
    Requires authentication.
    """
    try:
        logger.info("Backup list requested")
        backup_manager = BackupManager()
        backups = backup_manager.list_backups()
        
        return jsonify({
            "count": len(backups),
            "backups": [
                {
                    "name": b["name"],
                    "size_mb": round(b["size"] / (1024 * 1024), 2),
                    "created": b["created"].isoformat(),
                }
                for b in backups
            ],
        }), 200
    except Exception as e:
        logger.error(f"Backup list failed: {str(e)}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/backup/cleanup", methods=["POST"])
@require_auth
def cleanup_backups():
    """
    POST /api/backup/cleanup
    Remove old backups based on retention policy.
    Requires authentication.
    
    Request body: {"keep_days": 30, "keep_count": 10}
    """
    try:
        logger.info("Backup cleanup requested")
        data = request.get_json(silent=True) or {}
        keep_days = data.get("keep_days", 30)
        keep_count = data.get("keep_count", 10)
        
        backup_manager = BackupManager()
        deleted = backup_manager.cleanup_old_backups(keep_days, keep_count)
        
        return jsonify({
            "message": f"Cleanup complete",
            "deleted_count": deleted,
        }), 200
    except Exception as e:
        logger.error(f"Backup cleanup failed: {str(e)}")
        return jsonify({"error": str(e)}), 500


@app.route("/")
@app.route("/dashboard")
def render_dashboard():
    """Serve the main dashboard HTML page."""
    return render_template("dashboard.html", initial_view="dashboard")


@app.route("/login")
@app.route("/security")
def render_security():
    """Serve the main dashboard HTML page."""
    return render_template("dashboard.html", initial_view="security")


# ── Ingest & Process ──────────────────────────────────────────────

@app.route("/api/ingest", methods=["POST"])
@require_auth
def ingest():
    """
    POST /api/ingest
    Re-parses the log file, runs the rule engine, clears the old
    database, and stores fresh alerts.  Returns a summary JSON.

    This endpoint is called when the user clicks "Re-ingest Logs"
    on the dashboard. Requires authentication.
    """
    logger.info("Ingest request received")
    try:
        # Parse logs, evaluate rules, and refresh the alerts table
        logs_parsed, alerts_found = _ingest_events()
        if not logs_parsed:
            logger.warning(f"No events parsed from log sources")
            return jsonify({"error": f"No events parsed from log sources"}), 400

        # Return a summary to the frontend
        logger.info(f"Ingest successful: {logs_parsed} logs, {alerts_found} alerts")
        return jsonify({
            "message":      "Ingestion complete",
            "logs_parsed":  logs_parsed,
            "alerts_found": alerts_found,
        }), 200
    except SIEMException as e:
        return jsonify({"error": str(e)}), 500


# ── Statistics for Dashboard Cards ────────────────────────────────

@app.route("/api/stats")
@require_auth
def stats():
    """
    GET /api/stats
    Returns counts used by the top summary cards:
        total_alerts, high_alerts, medium_alerts, low_alerts
    Also returns total logs_processed (stored separately).
    Requires authentication.
    """
    logger.debug("Stats requested")
    stats_data = db.get_stats()

    # Re-count lines across all configured log sources.
    log_count = 0
    for source in LOG_SOURCES:
        try:
            with open(source, "r", encoding="utf-8", errors="ignore") as f:
                log_count += sum(1 for line in f if line.strip())
        except FileNotFoundError:
            continue

    stats_data["logs_processed"] = log_count
    stats_data["log_sources"] = LOG_SOURCES
    stats_data["monitor"] = {
        "enabled": monitor_state["enabled"],
        "interval_seconds": monitor_state["interval_seconds"],
        "last_run": monitor_state["last_run"],
    }
    return jsonify(stats_data)


# ── Alerts Table with Filtering ───────────────────────────────────

@app.route("/api/alerts")
@require_auth
def alerts():
    """
    GET /api/alerts
    Returns the alerts list.  Supports optional query parameters:
        severity   = Low | Medium | High
        start_time = YYYY-MM-DD HH:MM:SS
        end_time   = YYYY-MM-DD HH:MM:SS
        limit      = integer (default 200)
    Requires authentication.
    """
    logger.debug("Alerts requested")
    severity   = request.args.get("severity")
    start_time = request.args.get("start_time")
    end_time   = request.args.get("end_time")
    limit      = int(request.args.get("limit", 200))

    data = db.get_alerts(severity=severity,
                         start_time=start_time,
                         end_time=end_time)
    return jsonify(data[:limit])


# ── Chart Data ────────────────────────────────────────────────────

@app.route("/api/charts/severity")
@require_auth
def chart_severity():
    """
    GET /api/charts/severity
    Returns severity distribution for the doughnut chart.
    Example: {"High": 12, "Medium": 8, "Low": 5}
    Requires authentication.
    """
    return jsonify(db.get_severity_distribution())


@app.route("/api/charts/timeline")
@require_auth
def chart_timeline():
    """
    GET /api/charts/timeline
    Returns daily alert counts for the line chart.
    Example: [{"date": "2024-03-28", "count": 22}, ...]
    Requires authentication.
    """
    return jsonify(db.get_alerts_over_time())


@app.route("/api/evaluation")
@require_auth
def evaluation():
    """
    GET /api/evaluation
    Returns detection, performance, and resource metrics for objective tracking.
    Requires authentication.
    """
    return jsonify(last_eval_snapshot)


@app.route("/api/monitor", methods=["GET", "POST"])
@require_auth
def monitor_control():
    """
    GET  /api/monitor  -> monitor status
    POST /api/monitor  -> toggle status or update interval
    body: {"enabled": bool, "interval_seconds": int}
    Requires authentication.
    """
    if request.method == "POST":
        logger.info("Monitor control request")
        data = request.get_json(silent=True) or {}
        if "enabled" in data:
            monitor_state["enabled"] = bool(data["enabled"])
            logger.info(f"Monitor enabled: {monitor_state['enabled']}")
        if "interval_seconds" in data:
            try:
                interval = int(data["interval_seconds"])
                monitor_state["interval_seconds"] = max(1, interval)
                logger.info(f"Monitor interval set to: {interval}s")
            except (TypeError, ValueError):
                return jsonify({"error": "interval_seconds must be an integer"}), 400

    return jsonify({
        "enabled": monitor_state["enabled"],
        "interval_seconds": monitor_state["interval_seconds"],
        "last_run": monitor_state["last_run"],
        "sources": LOG_SOURCES,
    })


# ─────────────────────────────────────────────────────────────────
# STARTUP
# ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    try:
        logger.info("=" * 60)
        logger.info("PulseSIEM Dashboard Starting")
        logger.info("=" * 60)
        
        # Initialize database
        db.init_db()
        logger.info(f"Database initialized: {Config.DATABASE_PATH}")
        
        # Auto-populate alerts the first time the app starts with an empty DB.
        if db.get_stats().get("total_alerts", 0) == 0:
            logs_parsed, alerts_found = _ingest_events()
            logger.info(f"Auto-ingest at startup: logs={logs_parsed}, alerts={alerts_found}")
        else:
            now = time.perf_counter()
            existing_alerts = db.get_stats().get("total_alerts", 0)
            _update_eval_snapshot(now, now, 0, existing_alerts)
            logger.info(f"Existing alerts found: {existing_alerts}")

        # Start background monitor thread
        threading.Thread(target=_monitor_loop, daemon=True).start()
        logger.info("Background monitor thread started")
        
        logger.info("=" * 60)
        logger.info("  PulseSIEM Dashboard – http://127.0.0.1:5000")
        logger.info(f"  Authentication: {'Enabled' if Config.ENABLE_AUTH else 'Disabled'}")
        logger.info("=" * 60)
        
        # Run Flask app
        app.run(debug=Config.FLASK_DEBUG, host="0.0.0.0", port=5000)
    except Exception as e:
        logger.critical(f"Failed to start application: {str(e)}", exc_info=True)
        raise
