# modules/rule_engine.py
# ─────────────────────────────────────────────────────────────────
# RULE ENGINE MODULE
# Applies a set of detection rules to parsed log events and
# produces alert dictionaries when a rule is triggered.
#
# Each rule is a plain Python dict describing:
#   name        – unique rule identifier
#   description – human-readable explanation
#   severity    – 'Low' | 'Medium' | 'High'
#   check()     – a function(events, index) → bool
#
# This is a stateless, pure rule engine: call evaluate_events()
# with the full list of parsed events and get back a list of alerts.
# ─────────────────────────────────────────────────────────────────

from datetime import timedelta

# ──────────────────────────────────────────────────────────────────
# RULE DEFINITIONS
# Add new rules by appending to this list.
# ──────────────────────────────────────────────────────────────────

RULES = [

    # ── Rule 1: Single SSH login failure ──────────────────────────
    {
        "name":        "SSH_FAILED_LOGIN",
        "description": "A failed SSH login attempt was detected.",
        "severity":    "Low",
        "check": lambda events, i: events[i]["event_type"] == "SSH_LOGIN_FAILED",
    },

    # ── Rule 2: Brute-force – 5+ failures from same IP in 2 min ──
    {
        "name":        "BRUTE_FORCE_DETECTED",
        "description": "5 or more failed SSH logins from the same IP within 2 minutes.",
        "severity":    "High",
        "check": lambda events, i: _brute_force_check(events, i, threshold=5, window_minutes=2),
    },

    # ── Rule 3: Successful root login ─────────────────────────────
    {
        "name":        "ROOT_LOGIN_SUCCESS",
        "description": "Successful SSH login as root — high risk action.",
        "severity":    "High",
        "check": lambda events, i: (
            events[i]["event_type"] == "SSH_LOGIN_SUCCESS" and
            events[i]["user"] == "root"
        ),
    },

    # ── Rule 4: Login from an unknown / suspicious IP ─────────────
    {
        "name":        "LOGIN_FROM_EXTERNAL_IP",
        "description": "Successful login from a non-RFC1918 (external/public) IP address.",
        "severity":    "Medium",
        "check": lambda events, i: (
            events[i]["event_type"] == "SSH_LOGIN_SUCCESS" and
            not _is_private_ip(events[i]["ip_address"])
        ),
    },

    # ── Rule 5: Sudo command executed ────────────────────────────
    {
        "name":        "SUDO_USAGE",
        "description": "A user executed a command with sudo (elevated privileges).",
        "severity":    "Low",
        "check": lambda events, i: events[i]["event_type"] == "SUDO_COMMAND",
    },

    # ── Rule 6: Sudo used to read sensitive files ─────────────────
    {
        "name":        "SENSITIVE_FILE_ACCESS",
        "description": "Sudo command accessing sensitive system files (/etc/shadow, /etc/passwd).",
        "severity":    "High",
        "check": lambda events, i: (
            events[i]["event_type"] == "SUDO_COMMAND" and
            any(f in events[i]["raw"] for f in ["/etc/shadow", "/etc/passwd"])
        ),
    },

    # ── Rule 7: Login by invalid / non-existent user ──────────────
    {
        "name":        "INVALID_USER_LOGIN",
        "description": "Login attempt using a username that does not exist on the system.",
        "severity":    "Medium",
        "check": lambda events, i: (
            events[i]["event_type"] == "SSH_LOGIN_FAILED" and
            "invalid user" in events[i]["raw"].lower()
        ),
    },

    # ── Rule 8: After-hours login (10 PM – 5 AM) ─────────────────
    {
        "name":        "AFTER_HOURS_LOGIN",
        "description": "Successful login outside normal business hours (10 PM – 5 AM).",
        "severity":    "Medium",
        "check": lambda events, i: (
            events[i]["event_type"] == "SSH_LOGIN_SUCCESS" and
            (events[i]["timestamp"].hour >= 22 or events[i]["timestamp"].hour <= 5)
        ),
    },
]


# ──────────────────────────────────────────────────────────────────
# HELPER FUNCTIONS
# ──────────────────────────────────────────────────────────────────

def _is_private_ip(ip: str) -> bool:
    """Return True if the IP is an RFC 1918 private address or localhost."""
    private_prefixes = ("10.", "192.168.", "172.16.", "172.17.", "172.18.",
                        "172.19.", "172.20.", "172.21.", "172.22.", "172.23.",
                        "172.24.", "172.25.", "172.26.", "172.27.", "172.28.",
                        "172.29.", "172.30.", "172.31.", "127.", "localhost")
    return any(ip.startswith(p) for p in private_prefixes)


def _brute_force_check(events: list, index: int, threshold: int, window_minutes: int) -> bool:
    """
    Return True if the event at `index` is a failed SSH login AND there are
    at least `threshold` failed logins from the same IP within `window_minutes`
    ending at this event's timestamp.
    """
    current = events[index]
    if current["event_type"] != "SSH_LOGIN_FAILED":
        return False

    ip      = current["ip_address"]
    ts      = current["timestamp"]
    window  = timedelta(minutes=window_minutes)
    count   = 0

    for event in events:
        if (event["event_type"] == "SSH_LOGIN_FAILED" and
                event["ip_address"] == ip and
                ts - window <= event["timestamp"] <= ts):
            count += 1

    return count >= threshold


# ──────────────────────────────────────────────────────────────────
# MAIN EVALUATION FUNCTION
# ──────────────────────────────────────────────────────────────────

def evaluate_events(events: list[dict]) -> list[dict]:
    """
    Run every rule against every event.
    Returns a list of alert dicts, one per (event, rule) pair that triggered.

    Alert dict keys:
        timestamp   – when the triggering event occurred
        rule_name   – identifier of the rule that fired
        description – human-readable alert description
        severity    – 'Low' | 'Medium' | 'High'
        user        – user from the triggering event
        ip_address  – IP from the triggering event
        raw_log     – original log line
    """
    alerts = []
    seen   = set()      # de-duplicate identical (rule, raw_log) pairs

    for idx, event in enumerate(events):
        for rule in RULES:
            try:
                triggered = rule["check"](events, idx)
            except Exception as e:
                # Never let a broken rule crash the engine
                print(f"[RULE ENGINE] Rule '{rule['name']}' raised an error: {e}")
                triggered = False

            if triggered:
                dedup_key = (rule["name"], event["raw"])
                if dedup_key in seen:
                    continue         # same alert already recorded; skip
                seen.add(dedup_key)

                alerts.append({
                    "timestamp":   event["timestamp"].strftime("%Y-%m-%d %H:%M:%S"),
                    "rule_name":   rule["name"],
                    "description": rule["description"],
                    "severity":    rule["severity"],
                    "user":        event["user"],
                    "ip_address":  event["ip_address"],
                    "raw_log":     event["raw"],
                    "source":      event.get("source", "unknown"),
                })

    print(f"[RULE ENGINE] Generated {len(alerts)} alerts from {len(events)} events")
    return alerts
