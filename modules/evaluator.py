import os
import time
import json
from typing import Any


def _safe_div(n: float, d: float) -> float:
    return n / d if d else 0.0


def compute_detection_metrics(alerts: list[dict], labels_path: str) -> dict[str, Any]:
    """
    Compute classification metrics from a labeled dataset.

    Label format (JSON array):
    [
      {
        "raw": "original log line",
        "is_suspicious": true,
        "expected_rule": "BRUTE_FORCE_DETECTED"
      }
    ]
    """
    if not os.path.exists(labels_path):
        return {
            "available": False,
            "message": f"Labels file not found: {labels_path}",
        }

    with open(labels_path, "r", encoding="utf-8") as f:
        labels = json.load(f)

    if not isinstance(labels, list) or not labels:
        return {
            "available": False,
            "message": "Labels file is empty or invalid.",
        }

    alert_raw_set = {a.get("raw_log", "") for a in alerts}
    alert_rules_by_raw: dict[str, set[str]] = {}
    for a in alerts:
        raw = a.get("raw_log", "")
        alert_rules_by_raw.setdefault(raw, set()).add(a.get("rule_name", ""))

    tp = fp = tn = fn = 0
    rule_expected_count = 0
    rule_correct_count = 0

    for row in labels:
        raw = row.get("raw", "")
        truth = bool(row.get("is_suspicious", False))
        predicted = raw in alert_raw_set

        if predicted and truth:
            tp += 1
        elif predicted and not truth:
            fp += 1
        elif not predicted and truth:
            fn += 1
        else:
            tn += 1

        expected_rule = row.get("expected_rule")
        if truth and expected_rule:
            rule_expected_count += 1
            if expected_rule in alert_rules_by_raw.get(raw, set()):
                rule_correct_count += 1

    total = tp + fp + tn + fn
    precision = _safe_div(tp, tp + fp)
    recall = _safe_div(tp, tp + fn)
    f1 = _safe_div(2 * precision * recall, precision + recall)
    accuracy = _safe_div(tp + tn, total)
    rule_match_accuracy = _safe_div(rule_correct_count, rule_expected_count)

    return {
        "available": True,
        "samples": total,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "accuracy": round(accuracy, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "rule_match_accuracy": round(rule_match_accuracy, 4),
    }


def capture_resource_metrics() -> dict[str, Any]:
    """Capture process resource usage with graceful fallback if psutil is unavailable."""
    try:
        import psutil  # type: ignore

        process = psutil.Process(os.getpid())
        cpu = process.cpu_percent(interval=0.05)
        rss_mb = process.memory_info().rss / (1024 * 1024)
        return {
            "available": True,
            "cpu_percent": round(cpu, 2),
            "memory_rss_mb": round(rss_mb, 2),
            "threads": process.num_threads(),
        }
    except Exception as e:
        return {
            "available": False,
            "message": f"resource metrics unavailable: {e}",
        }


def build_performance_metrics(start_time: float, end_time: float, logs_parsed: int, alerts_found: int) -> dict[str, Any]:
    duration_ms = max((end_time - start_time) * 1000.0, 0.01)
    eps = logs_parsed / (duration_ms / 1000.0)
    aps = alerts_found / (duration_ms / 1000.0)
    return {
        "ingest_duration_ms": round(duration_ms, 2),
        "events_per_second": round(eps, 2),
        "alerts_per_second": round(aps, 2),
        "logs_parsed": logs_parsed,
        "alerts_found": alerts_found,
        "captured_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
