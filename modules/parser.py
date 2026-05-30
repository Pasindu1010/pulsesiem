# modules/parser.py
# ─────────────────────────────────────────────────────────────────
# LOG PARSER MODULE
# Responsible for reading raw log files and converting each line
# into a structured Python dictionary (timestamp, event_type,
# user, ip_address, raw_message).
# ─────────────────────────────────────────────────────────────────

import re
from datetime import datetime
from typing import Iterable

# ── Regex patterns for known log formats ──────────────────────────

# Pattern: syslog-style  "Mar 28 08:01:12 server01 sshd[1234]: ..."
SYSLOG_PATTERN = re.compile(
    r'^(?P<month>\w+)\s+(?P<day>\d+)\s+(?P<time>\d+:\d+:\d+)'   # date/time
    r'\s+\S+'                                                      # hostname
    r'\s+(?P<process>\S+):\s+(?P<message>.+)$'                   # process + message
)

# Patterns to extract specific event details from the message text
SSH_ACCEPTED  = re.compile(r'Accepted (?:password|publickey) for (\S+) from (\S+)')
SSH_FAILED    = re.compile(r'Failed password for (?:invalid user )?(\S+) from (\S+)')
SUDO_COMMAND  = re.compile(r'(\S+)\s*:.*USER=(\S+)\s*;\s*COMMAND=(.+)')


def parse_line(raw_line: str, source: str = "unknown") -> dict | None:
    """
    Parse a single log line into a structured dictionary.

    Returns a dict with keys:
        timestamp   – Python datetime object
        event_type  – human-readable label, e.g. 'SSH_LOGIN_SUCCESS'
        user        – username involved (may be 'unknown')
        ip_address  – source IP address (may be 'N/A')
        raw         – the original log line (for reference)

    Returns None if the line cannot be parsed.
    """
    raw_line = raw_line.strip()
    if not raw_line:
        return None  # skip blank lines

    match = SYSLOG_PATTERN.match(raw_line)
    if not match:
        return None  # skip lines that don't match expected format

    # ── Build a timestamp from the parsed date parts ───────────────
    month = match.group("month")
    day   = match.group("day")
    time  = match.group("time")
    year  = datetime.now().year        # assume current year (logs rarely span years)

    try:
        timestamp = datetime.strptime(f"{month} {day} {year} {time}", "%b %d %Y %H:%M:%S")
    except ValueError:
        return None  # malformed date; skip

    message    = match.group("message")
    event_type = "UNKNOWN"
    user       = "unknown"
    ip_address = "N/A"

    # ── Classify the event by matching message patterns ────────────

    accepted = SSH_ACCEPTED.search(message)
    if accepted:
        event_type = "SSH_LOGIN_SUCCESS"
        user       = accepted.group(1)
        ip_address = accepted.group(2)

    elif SSH_FAILED.search(message):
        failed = SSH_FAILED.search(message)
        event_type = "SSH_LOGIN_FAILED"
        user       = failed.group(1)
        ip_address = failed.group(2)

    elif SUDO_COMMAND.search(message):
        sudo = SUDO_COMMAND.search(message)
        event_type = "SUDO_COMMAND"
        user       = sudo.group(1)
        ip_address = "localhost"      # sudo is always local

    return {
        "timestamp":   timestamp,
        "event_type":  event_type,
        "user":        user,
        "ip_address":  ip_address,
        "raw":         raw_line,
        "source":      source,
    }


def parse_lines(lines: Iterable[str], source: str = "unknown") -> list[dict]:
    """
    Parse raw log lines from any iterable source.
    Returns only successfully parsed events.
    """
    events = []
    for line in lines:
        parsed = parse_line(line, source=source)
        if parsed:
            events.append(parsed)
    return events


def parse_log_file(filepath: str) -> list[dict]:
    """
    Read every line of a log file and return a list of parsed event dicts.
    Lines that cannot be parsed are silently skipped.
    """
    events = []
    try:
        with open(filepath, "r") as f:
            events = parse_lines(f, source=filepath)
    except FileNotFoundError:
        print(f"[PARSER] ERROR – file not found: {filepath}")

    print(f"[PARSER] Parsed {len(events)} events from '{filepath}'")
    return events
