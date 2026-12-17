#!/usr/bin/env python3
"""Recompute cost per verified outcome for the published interactive studies.

Each CSV represents one version, task set and design. Keep every attempt.
A team row already includes its coordinator and worker. Elapsed time includes
the wait for the worker. Never add the worker's duration again. This script
has no provider, account or network access.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1] / "reports" / "v0.6.0" / "interactive"
STUDIES = ("release-h-economy", "release-i-economy", "release-i-actors",
           "context-i-actors", "validation-k-actors", "validation-l-actors", "validation-m-actors",
           "validation-n-actors")
ARMS = ("native", "lane")
METRICS = ("total_tokens", "standard_equivalent", "process_seconds")


def _value(raw):
    if raw in ("", None):
        return None
    value = float(raw)
    if not math.isfinite(value) or value < 0:
        raise ValueError("expected a finite non-negative measurement")
    return value


def _change(native, lane):
    if not native or lane is None:
        return None
    return 100 * (lane / native - 1)


def _outcome(value):
    if value not in ("True", "False"):
        raise ValueError("missing or invalid outcome")
    return value == "True"


def compare(rows, team=False):
    """Use one complete pair per task. Missing counters make totals unknown."""
    tasks = {}
    prefix = "team_" if team else ""
    labels = {"Native locked": "native", "Lane Economy": "lane"} if team else dict(zip(ARMS, ARMS))
    for row in rows:
        task = row["case"]
        pair = tasks.setdefault(task, {})
        arm = labels.get(row["arm"])
        if not task or arm is None or arm in pair:
            raise ValueError("unknown or duplicate task arm")
        record = {key: _value(row[prefix + key]) for key in METRICS}
        record["strict"] = _outcome(row["strict"])
        record["functional"] = _outcome(row["functional"])
        if record["strict"] and not record["functional"]:
            raise ValueError("workflow pass without a functional pass")
        pair[arm] = record
    if not tasks or any(len(pair) != 2 for pair in tasks.values()):
        raise ValueError("incomplete matched set")
    results = {"pairs": len(tasks)}
    for arm in ARMS:
        observations = [pair[arm] for pair in tasks.values()]
        passes = sum(r["strict"] for r in observations)
        summary = dict(verified=passes, functional=sum(r["functional"] for r in observations))
        for metric in METRICS:
            values = [row[metric] for row in observations]
            missing = values.count(None)
            total = sum(values) if not missing else None
            summary[metric] = dict(
                missing=missing, total=total,
                per_verified=total / passes if passes and total is not None else None,
                median=None if missing else median(values),
                p95=None if missing else sorted(values)[math.ceil(.95 * len(values)) - 1],
            )
        results[arm] = summary
    for metric in METRICS:
        diff = {key: _change(*(results[arm][metric][key] for arm in ARMS))
                for key in ("total", "per_verified")}
        pairs = [(p["native"][metric], p["lane"][metric]) for p in tasks.values()]
        diffs = [b - a for a, b in pairs if a is not None and b is not None]
        diff.update(lower=sum(d < 0 for d in diffs), higher=sum(d > 0 for d in diffs),
                    tied=diffs.count(0), missing=len(pairs) - len(diffs))
        results[metric + "_change_pct"] = diff
    return results


def replay():
    results = {}
    for study in STUDIES:
        with (ROOT / (study + ".csv")).open(encoding="utf-8", newline="") as stream:
            results[study] = compare(csv.DictReader(stream), team=study.endswith("-economy"))
    return results


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2, allow_nan=False))
