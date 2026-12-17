#!/usr/bin/env python3
"""Recompute cost per verified outcome for the published interactive studies.

Each CSV represents one version, task set and design. Keep every attempt.
A team row already includes its coordinator and worker. Elapsed time includes
the wait for the worker. Never add the worker's duration again. This script
has no provider, account or network access.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import random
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


PROJECTS = ROOT.parents[2] / "docs" / "releases" / "v0.6.1.md"
PROJECT_HEADER = ("project", "order", "scope", "arm", "binding", "first", "strict", "input", "cached",
                  "output", "reasoning", "elapsed_us", "worker_us", "usage_steps")
PROJECT_COUNTS = {"S": 12, "T": 8, "J": 8, "X": 12}
# The fourth study is a separately registered three-arm confirmation.
CONFIRMATION_ORDER = ("NPB", "BPN", "PNB", "BNP", "NBP", "PBN")
CONTRASTS = ("SN", "LP", "AP", "AL", "AN", "LN", "PN")
# Per million tokens, OpenAI standard equivalents captured on 2026-12-17.
# Input, cached input and output. These are neither invoices nor plan debits.
RATES = {"astra": (200, 10, 1000), "terra": (25, 1.25, 125), "sol": (50, 2.5, 250)}


def _arms(study):
    return "NPB" if study == "X" else "NSPLA"


def project_records(text):
    """Read the compact table embedded beside the findings. Reject partial receipts."""
    before, start, after = text.partition("<!-- project-attempts -->\n```csv\n")
    table, end, _ = after.partition("\n```\n")
    reader = csv.DictReader(io.StringIO(table))
    if not before or not start or not end or tuple(reader.fieldnames or ()) != PROJECT_HEADER:
        raise ValueError("missing project receipts")
    data = {}
    for row in reader:
        if set(row) != set(PROJECT_HEADER) or any(not value for value in row.values()):
            raise ValueError("incomplete receipt")
        project, order, arm = row["project"], row["order"], row["arm"]
        expected_arms = _arms(project[0])
        if (len(order) != len(expected_arms) or set(order) != set(expected_arms)
                or len(arm) != 1 or arm not in order):
            raise ValueError("invalid assignment")
        case = data.setdefault(project, {})
        if arm in case:
            raise ValueError("duplicate assignment")
        values = []
        for key in PROJECT_HEADER[5:]:
            value = row[key]
            if not value.isascii() or not value.isdecimal() or len(value) > 12:
                raise ValueError("expected non-negative integer")
            values.append(int(value))
        first, strict, total_in, cached, out, reasoning, elapsed, worker, steps = values
        if not (strict <= first <= 1 and 0 <= cached <= total_in and 0 <= reasoning <= out
                and 0 < worker <= elapsed and steps and total_in + out):
            raise ValueError("invalid outcomes or counters")
        if row["scope"] not in ("1", "2"):
            raise ValueError("unknown file scope")
        model = ("terra" if row["scope"] == "1" else "sol") if arm == "A" else "astra"
        if arm == "B" and row["scope"] == "1":
            model = "terra"
        if row["binding"] != {"astra": "AH", "terra": "TM", "sol": "SH"}[model]:
            raise ValueError("unmatched host acknowledgement")
        ir, cr, oor = RATES[model]
        credits = ((total_in - cached) * ir + cached * cr + out * oor) / 1_000_000
        case[arm] = dict(order=order, scope=row["scope"], first=first, strict=strict,
                         total_tokens=total_in + out, standard_equivalent=credits,
                         process_seconds=elapsed / 1_000_000, uncached_and_output=total_in - cached + out,
                         cached_input=cached, output=out, reasoning=reasoning, steps=steps)
    expected = {f"{study}{i:02}" for study, n in PROJECT_COUNTS.items() for i in range(1, n + 1)}
    if set(data) != expected:
        raise ValueError("missing or unexpected project")
    for name, case in data.items():
        scopes = {row["scope"] for row in case.values()}
        expected_scope = 1 if int(name[1:]) <= PROJECT_COUNTS[name[0]] // 2 else 2
        if (set(case) != set(_arms(name[0])) or len({row["order"] for row in case.values()}) != 1
                or scopes != {str(expected_scope)}):
            raise ValueError("unmatched project")
        if name[0] == "X" and case["B"]["order"] != CONFIRMATION_ORDER[(int(name[1:]) - 1) % 6]:
            raise ValueError("incorrect confirmation order")
    return data


def _project_comparison(cases, contrast):
    enriched = []
    for name, case in cases:
        for key, role in zip(contrast, ("lane", "native")):
            row = case[key]
            enriched.append(dict(case=name, arm=role, strict=str(bool(row["strict"])),
                                 functional=str(bool(row["first"])),
                                 **{k: str(row[k]) for k in METRICS}))
    result = compare(enriched)
    for key, role in zip(contrast, ("lane", "native")):
        for field in ("uncached_and_output", "cached_input", "output", "reasoning", "steps"):
            result[role][field] = sum(pair[key][field] for _, pair in cases)
        # Some contrasts compare two native or two Lane settings. Keep their real identities.
        result[key] = result.pop(role)
    return result


def replay_projects(text, draws=0):
    """Compare only within a study. Resample whole tasks, including failed arms."""
    if type(draws) is not int or not 0 <= draws <= 20000:
        raise ValueError("invalid sample count")
    data = project_records(text)
    result = {}
    for study, n in PROJECT_COUNTS.items():
        cases = [(name, data[name]) for name in sorted(data) if name.startswith(study)]
        contrasts = ("BP", "BN", "PN") if study == "X" else CONTRASTS
        groups = {key: _project_comparison(cases, key) for key in contrasts}
        result[study] = groups
        for comp in groups.values():
            for metric in METRICS:
                value = comp[metric + "_change_pct"]["per_verified"]
                comp[metric + "_change_pct"]["savings_pct"] = -value if value is not None else None
        if draws:
            rng = random.Random(20261217)
            samples = [[rng.randrange(n) for _ in range(n)] for _ in range(draws)]
            for metric in METRICS:
                per_pass = {}
                for arm in _arms(study):
                    costs = [case[arm][metric] for _, case in cases]
                    passes = [case[arm]["strict"] for _, case in cases]
                    ratios = []
                    for sample in samples:
                        count = sum(passes[i] for i in sample)
                        ratios.append(sum(costs[i] for i in sample) / count if count else None)
                    per_pass[arm] = ratios
                for key, comp in groups.items():
                    savings = sorted(-_change(a, b) for a, b in zip(per_pass[key[1]], per_pass[key[0]])
                                     if a and b is not None)
                    interval = comp[metric + "_change_pct"]
                    interval["defined_draws"] = len(savings)
                    interval["savings_95_pct"] = (
                        [savings[math.ceil(q * len(savings) / 1000) - 1] for q in (25, 975)]
                        if savings else None
                    )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--projects", action="store_true", help="repeat the 0.6.1 project comparisons")
    parser.add_argument("--intervals", action="store_true", help="resample projects 20,000 times")
    args = parser.parse_args()
    if args.intervals and not args.projects:
        parser.error("--intervals requires --projects")
    result = (replay_projects(PROJECTS.read_text(encoding="utf-8"), 20000 if args.intervals else 0)
              if args.projects else replay())
    print(json.dumps(result, indent=2, allow_nan=False))
