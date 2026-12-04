"""Deterministic signal-integrity checks for fictional educational data only."""
import math
import time
from collections import Counter

EXPECTED_INTERVAL_MS = 5000
MAX_SAMPLES = 120
MIN_FLATLINE_POINTS = 6
VALUE_BOUNDS = {"hr": (30.0, 220.0), "spo": (70.0, 100.0), "sys": (50.0, 250.0), "temp": (30.0, 43.0), "rr": (4.0, 60.0)}
LABELS = {"hr": "Heart rate", "spo": "SpO2", "sys": "Systolic pressure", "temp": "Temperature", "rr": "Respiratory rate"}
SCENARIOS = {
    "nominal": "Complete, timely sample stream",
    "missing": "One missing sample / cadence gap",
    "stale": "Delayed stream / stale latest sample",
    "duplicate": "Duplicate timestamp and sequence",
    "flatline": "Constant heart-rate signal",
    "out_of_range": "Illustrative input outside sanity bounds",
    "irregular": "Irregular sample timing",
}

def _is_number(value):
    return type(value) in (int, float) and math.isfinite(value)

def make_demo_samples(scenario="nominal", now_ms=None):
    """Create a fictional stream; never accepts or stores patient data."""
    if scenario not in SCENARIOS:
        raise ValueError("Unknown signal-quality scenario")
    now = int(time.time() * 1000) if now_ms is None else int(now_ms)
    samples = []
    for index in range(12):
        samples.append({
            "sequence": index + 1,
            "timestamp_ms": now - (11 - index) * EXPECTED_INTERVAL_MS,
            "values": {"hr": 76 + index % 4, "spo": 97 - index % 2,
                       "sys": 118 + index % 3, "temp": round(36.7 + index % 2 * 0.1, 1),
                       "rr": 15 + index % 3},
        })
    if scenario == "missing":
        samples.pop(5)
    elif scenario == "stale":
        for sample in samples:
            sample["timestamp_ms"] -= 60_000
    elif scenario == "duplicate":
        duplicate = dict(samples[-1])
        duplicate["values"] = dict(samples[-1]["values"])
        samples.append(duplicate)
    elif scenario == "flatline":
        for sample in samples:
            sample["values"]["hr"] = 78
    elif scenario == "out_of_range":
        samples[-1]["values"]["spo"] = 145
    elif scenario == "irregular":
        samples[7]["timestamp_ms"] += 2_000
    return samples

def analyze(samples, expected_interval_ms=EXPECTED_INTERVAL_MS, now_ms=None):
    """Describe completeness, cadence, freshness and basic signal integrity."""
    if not isinstance(samples, list) or len(samples) > MAX_SAMPLES:
        raise ValueError("Provide a list of no more than 120 samples")
    if type(expected_interval_ms) is not int or not 1000 <= expected_interval_ms <= 60000:
        raise ValueError("Expected interval must be an integer from 1000 to 60000 ms")
    now = int(time.time() * 1000) if now_ms is None else int(now_ms)
    clean = []
    for sample in samples:
        if not isinstance(sample, dict) or type(sample.get("timestamp_ms")) is not int:
            raise ValueError("Each sample needs an integer timestamp_ms")
        if type(sample.get("sequence")) is not int or sample["sequence"] < 0:
            raise ValueError("Each sample needs a non-negative integer sequence")
        if not isinstance(sample.get("values"), dict):
            raise ValueError("Each sample needs a values object")
        safe_values = {metric: sample["values"].get(metric) if _is_number(sample["values"].get(metric)) else None for metric in VALUE_BOUNDS}
        clean.append({"timestamp_ms": sample["timestamp_ms"], "sequence": sample["sequence"], "values": safe_values})

    flags = []
    def flag(code, severity, title, detail):
        flags.append({"code": code, "severity": severity, "title": title, "detail": detail})

    timestamps = [s["timestamp_ms"] for s in clean]
    sequences = [s["sequence"] for s in clean]
    tc, sc = Counter(timestamps), Counter(sequences)
    duplicate_timestamps = sum(n - 1 for n in tc.values() if n > 1)
    duplicate_sequences = sum(n - 1 for n in sc.values() if n > 1)
    out_of_order = sum(b < a for a, b in zip(timestamps, timestamps[1:]))
    unique_times = sorted(tc)
    missing_estimate, cadence_deviations = 0, []
    for first, second in zip(unique_times, unique_times[1:]):
        delta = second - first
        steps = max(1, int(math.floor(delta / expected_interval_ms + 0.5)))
        missing_estimate += max(0, steps - 1)
        if abs(delta - expected_interval_ms) > expected_interval_ms * 0.25:
            cadence_deviations.append(delta)
    latest_age = max(0, now - max(timestamps)) if timestamps else None
    future_samples = sum(t > now + expected_interval_ms for t in timestamps)
    coverage = round(100 * len(unique_times) / max(1, len(unique_times) + missing_estimate), 1)
    if not clean:
        flag("no_samples", "high", "No samples received", "The demo stream contains no observations.")
    if missing_estimate:
        flag("missing_samples", "warning", "Possible missing samples", f"Estimated {missing_estimate} missing interval(s) from timestamp gaps.")
    if duplicate_timestamps or duplicate_sequences:
        flag("duplicates", "high", "Duplicate records detected", f"{duplicate_timestamps} duplicate timestamp(s), {duplicate_sequences} duplicate sequence value(s).")
    if out_of_order:
        flag("out_of_order", "warning", "Out-of-order timestamps", f"{out_of_order} sample(s) arrived with timestamps earlier than the preceding sample.")
    if cadence_deviations:
        flag("irregular_cadence", "warning", "Irregular sample cadence", f"{len(cadence_deviations)} interval(s) differ from expected {expected_interval_ms} ms by more than 25%.")
    if latest_age is not None and latest_age > expected_interval_ms * 2.5:
        flag("stale", "high", "Latest sample is stale", f"The newest sample is {round(latest_age / 1000, 1)} seconds old.")
    if future_samples:
        flag("future_timestamp", "warning", "Future timestamps detected", f"{future_samples} sample timestamp(s) are more than one expected interval ahead of the analysis clock.")

    metric_report, flatline_metrics = {}, []
    for metric, (low, high) in VALUE_BOUNDS.items():
        numeric = [s["values"][metric] for s in clean if _is_number(s["values"][metric])]
        missing_values = len(clean) - len(numeric)
        if missing_values:
            flag("missing_values_" + metric, "warning", "Missing " + LABELS[metric] + " values",
                 f"{missing_values} sample(s) do not contain a finite numeric value for this metric.")
        outside = sum(v < low or v > high for v in numeric)
        if outside:
            flag("range_" + metric, "high", LABELS[metric] + " outside demo sanity bounds",
                 f"{outside} value(s) fall outside illustrative input bounds {low:g}–{high:g}.")
        tail = numeric[-MIN_FLATLINE_POINTS:]
        flatline = len(tail) == MIN_FLATLINE_POINTS and all(v == tail[0] for v in tail)
        if flatline:
            flatline_metrics.append(metric)
            flag("flatline_" + metric, "warning", "Possible " + LABELS[metric].lower() + " flatline",
                 f"The last {MIN_FLATLINE_POINTS} available values are identical; inspect the source signal.")
        metric_report[metric] = {
            "label": LABELS[metric], "valid_samples": len(numeric), "missing_values": missing_values,
            "out_of_bounds": outside, "minimum": min(numeric) if numeric else None,
            "maximum": max(numeric) if numeric else None, "demo_bounds": [low, high], "flatline": flatline,
        }
    high_flags = sum(f["severity"] == "high" for f in flags)
    status = "poor" if high_flags else ("review" if flags else "good")
    return {
        "scope": "fictional educational signal-quality demonstration; not clinical validation",
        "method": "VG-DQ-1 deterministic integrity checks", "scenario": None,
        "expected_interval_ms": expected_interval_ms, "sample_count": len(clean),
        "unique_timestamp_count": len(unique_times), "duplicate_timestamp_count": duplicate_timestamps,
        "duplicate_sequence_count": duplicate_sequences, "out_of_order_count": out_of_order,
        "estimated_missing_intervals": missing_estimate, "coverage_percent": coverage,
        "latest_age_ms": latest_age, "stale": bool(latest_age is not None and latest_age > expected_interval_ms * 2.5),
        "cadence_deviation_count": len(cadence_deviations), "future_timestamp_count": future_samples,
        "flatline_metrics": flatline_metrics, "metrics": metric_report, "status": status,
        "flags": flags, "samples": clean,
    }

def demo_report(scenario="nominal", now_ms=None):
    if scenario not in SCENARIOS:
        raise ValueError("Unknown signal-quality scenario")
    report = analyze(make_demo_samples(scenario, now_ms), now_ms=now_ms)
    report["scenario"] = scenario
    report["scenario_label"] = SCENARIOS[scenario]
    report["scope"] += "; no patient records are accepted or stored"
    return report
