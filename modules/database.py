# modules/database.py
# ─────────────────────────────────────────────────────────────────
# DATABASE MODULE
# Handles all SQLite operations: creating the alerts table,
# inserting alerts, querying with optional filters, and
# returning summary statistics used by the dashboard.
# ─────────────────────────────────────────────────────────────────

import sqlite3
import os

# Path to the SQLite database file (stored in the instance/ folder)
DB_PATH = os.path.join(os.path.dirname(__file__), "..", "instance", "siem.db")


def get_connection():
    """Open and return a connection to the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row   # rows behave like dicts
    return conn


def init_db():
    """
    Create the alerts table if it does not already exist.
    Call this once when the application starts.
    """
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp   TEXT    NOT NULL,
            rule_name   TEXT    NOT NULL,
            description TEXT,
            severity    TEXT    NOT NULL,
            user        TEXT,
            ip_address  TEXT,
            raw_log     TEXT,
            source      TEXT,
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Backward-compatible schema migration for older databases.
    cols = [row[1] for row in conn.execute("PRAGMA table_info(alerts)").fetchall()]
    if "source" not in cols:
        conn.execute("ALTER TABLE alerts ADD COLUMN source TEXT")

    conn.commit()
    conn.close()
    print("[DATABASE] Initialised – alerts table ready")


def clear_alerts():
    """Delete all rows from the alerts table (used before re-ingestion)."""
    conn = get_connection()
    conn.execute("DELETE FROM alerts")
    conn.commit()
    conn.close()
    print("[DATABASE] All alerts cleared")


def insert_alerts(alerts: list[dict]):
    """
    Bulk-insert a list of alert dicts into the database.
    Each dict must have keys: timestamp, rule_name, description,
    severity, user, ip_address, raw_log.
    """
    if not alerts:
        return

    conn = get_connection()
    conn.executemany("""
        INSERT INTO alerts
            (timestamp, rule_name, description, severity, user, ip_address, raw_log, source)
        VALUES
            (:timestamp, :rule_name, :description, :severity, :user, :ip_address, :raw_log, :source)
    """, alerts)
    conn.commit()
    conn.close()
    print(f"[DATABASE] Inserted {len(alerts)} alerts")


def get_alerts(severity: str = None, start_time: str = None, end_time: str = None) -> list[dict]:
    """
    Query the alerts table with optional filters.

    Parameters
    ----------
    severity   : filter by severity level ('Low', 'Medium', 'High')
    start_time : ISO timestamp string – only return alerts on/after this time
    end_time   : ISO timestamp string – only return alerts on/before this time

    Returns a list of dicts ordered newest-first.
    """
    query  = "SELECT * FROM alerts WHERE 1=1"
    params = []

    if severity:
        query  += " AND severity = ?"
        params.append(severity)

    if start_time:
        query  += " AND timestamp >= ?"
        params.append(start_time)

    if end_time:
        query  += " AND timestamp <= ?"
        params.append(end_time)

    query += " ORDER BY timestamp DESC"

    conn   = get_connection()
    rows   = conn.execute(query, params).fetchall()
    conn.close()

    return [dict(row) for row in rows]


def get_stats() -> dict:
    """
    Return summary statistics for the dashboard cards.

    Returns a dict with:
        total_alerts  – total number of alerts in the database
        high_alerts   – count of High-severity alerts
        medium_alerts – count of Medium-severity alerts
        low_alerts    – count of Low-severity alerts
    """
    conn  = get_connection()

    total  = conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0]
    high   = conn.execute("SELECT COUNT(*) FROM alerts WHERE severity='High'").fetchone()[0]
    medium = conn.execute("SELECT COUNT(*) FROM alerts WHERE severity='Medium'").fetchone()[0]
    low    = conn.execute("SELECT COUNT(*) FROM alerts WHERE severity='Low'").fetchone()[0]

    conn.close()

    return {
        "total_alerts":  total,
        "high_alerts":   high,
        "medium_alerts": medium,
        "low_alerts":    low,
    }


def get_alerts_over_time() -> list[dict]:
    """
    Return alert counts grouped by date, for the time-series line chart.
    Returns a list of {'date': 'YYYY-MM-DD', 'count': N} dicts.
    """
    conn = get_connection()
    rows = conn.execute("""
        SELECT SUBSTR(timestamp, 1, 10) AS date, COUNT(*) AS count
        FROM alerts
        GROUP BY date
        ORDER BY date ASC
    """).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_severity_distribution() -> dict:
    """
    Return the count of alerts per severity level for the pie/bar chart.
    Returns {'High': N, 'Medium': N, 'Low': N}.
    """
    conn = get_connection()
    rows = conn.execute("""
        SELECT severity, COUNT(*) AS count
        FROM alerts
        GROUP BY severity
    """).fetchall()
    conn.close()

    dist = {"High": 0, "Medium": 0, "Low": 0}
    for row in rows:
        dist[row["severity"]] = row["count"]
    return dist
