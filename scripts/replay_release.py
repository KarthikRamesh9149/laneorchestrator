#!/usr/bin/env python3
"""Recompute the v0.6.0 coverage tables from public CSVs, offline.

The inventory counts physical calls across every contrast. Family rows use
one locked Astra High pair per source ID. H rows describe a subset of those
pairs. A null total means at least one observation lacks a final counter.
Credit figures are standard-rate estimates. Elapsed seconds sum attempts.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from scripts import paired_evidence as evidence

REPORT = ROOT / "reports" / "v0.6.0"
# Source populations and the three validation plans are documented in sources.md.
FAMILIES = {
    "engineering": ("Original engineering", 128),
    "humanevalplus": ("HumanEval+ v0.1.10", 164),
    "mbppplus": ("MBPP+ v0.2.0", 378),
    "aider": ("Aider Polyglot", 225),
    "livecodebench": ("LiveCodeBench Lite v6 test6", 175),
    "verified": ("SWE-bench Verified", 500),
    "multilingual": ("SWE-bench Multilingual", 300),
    "pro": ("SWE-bench Pro public V2", 642),
    "4070d6cef56a7d20cb5dc98d5e10ada88a6b9440": ("Terminal-Bench 4.1.0", 66),
    "2fd12b88aafdd04a52c298e3940bcb189f9766d6": ("Terminal-Bench 2.0", 89),
}
SUPPLEMENTS = {
    "supplement-cpp-validation": ("Aider C++", 21),
    "supplement-other-validation": ("Aider other languages", 20),
    "supplement-lcbmore-validation": ("LiveCodeBench", 8),
}
USAGE = ("tokens", "standard_credits")
COUNTERS = USAGE + ("elapsed_s",)
METRICS = evidence.QUALITY + ("calls", "corrections", "reviews") + COUNTERS


def totals(pairs):
    return {arm: {k: evidence.total(p[arm][k] for p in pairs) for k in METRICS}
            for arm in evidence.ARMS}


def describe(trials, population, *, supplement=False):
    """Retain terminal errors for quality and report complete usage separately."""
    def collapse(final):
        pairs = []
        for task, arms in trials.items():
            pair = {arm: evidence.collapse(arms[arm], final) for arm in evidence.ARMS}
            pairs.append(dict(pair, task=task))
        return pairs

    pairs = collapse(True)
    result = dict(pairs=len(pairs), population=population, first=totals(collapse(False)), final=totals(pairs))
    known = [p for p in pairs if all(p[a][k] is not None for a in evidence.ARMS for k in USAGE)]
    if len(known) != len(pairs):
        result["complete_usage"] = dict(pairs=len(known), **totals(known))
    if supplement:
        result["changes"] = {k: evidence.comparison(pairs, k, draws=2000, seed=20261217)
                             for k in evidence.QUALITY + COUNTERS}
    return result


def analyse(streams, sources):
    """Validate all contrasts before selecting the one primary trial for each ID."""
    check = evidence.analyse(streams[0], additional=streams[1:], draws=0, strict=True)
    accounting = check["accounting"]
    if accounting["unique_external_controls"]:
        raise ValueError("missing original native controls")
    catalog = {}
    for s in sources:
        if not s["task"] or s["task"] in catalog:
            raise ValueError("empty or duplicate source ID")
        catalog[s["task"]] = s

    for stream in streams:
        stream.seek(0)
    calls = Counter()
    trials = defaultdict(lambda: {a: [] for a in evidence.ARMS})
    identities = {}
    for r in evidence.records(streams):
        task = r["task"]
        s = catalog.get(task)
        if not s or any(s[k] != r[k] for k in ("family", "revision", "language", "split")):
            raise ValueError("source metadata mismatch for " + task)
        if r["reused"] == "0" and r["call_status"] not in ("missing", "none"):
            calls[r["arm"]] += 1
        if (r["design"], r["mode"], r["base_model"], r["base_effort"]) != (
                "locked", "auto", "gpt-6.3-astra", "high"):
            continue
        identity = (r["manifest_sha256"], r["trial"])
        if identities.setdefault(task, identity) != identity:
            raise ValueError("multiple primary trials for " + task)
        trials[task][r["arm"]].append(evidence.decode(r))
    if trials.keys() != catalog.keys():
        raise ValueError("source IDs and locked trial IDs differ")
    if sum(calls.values()) != accounting["unique_calls"]:
        raise ValueError("duplicate physical call")

    families, supplements = defaultdict(dict), defaultdict(dict)
    for task, arms in trials.items():
        source = catalog[task]
        key = source["family"]
        if key == "terminalbench":
            key = source["dataset_revision"]
            if key != source["revision"]:
                raise ValueError("inconsistent Terminal-Bench revision")
        if key not in FAMILIES:
            raise ValueError("unknown source family or revision")
        families[key][task] = arms
        batch = arms["native"][0]["batch"]
        if batch in SUPPLEMENTS:
            supplements[batch][task] = arms

    def tables(groups, labels, supplement=False):
        return {name: describe(groups[k], size, supplement=supplement)
                for k, (name, size) in labels.items() if k in groups}

    cohorts = check["cohorts"]
    data = tables(families, FAMILIES)
    all_pairs = sum(c["planned_pairs"] for c in cohorts)
    return dict(files=len(streams), registrations=len({c["manifest_sha256"] for c in cohorts}),
                all_pairs=all_pairs, distinct_tasks=len(trials), excluded_pairs=all_pairs - len(trials),
                unique_calls=accounting["unique_calls"],
                all_calls_by_arm=calls, reused_references=accounting["reused_references"],
                unconfirmed_usage=accounting["unconfirmed_usage"],
                family_calls_by_arm={a: sum(s["final"][a]["calls"] for s in data.values())
                                     for a in evidence.ARMS},
                families=data, supplements=tables(supplements, SUPPLEMENTS, True))


def replay():
    paths = sorted((REPORT / "snapshots").glob("*.csv"))
    if len(paths) != 17:
        raise ValueError("expected 17 snapshot files")
    streams = [io.StringIO(p.read_text(encoding="utf-8")) for p in paths]
    with (REPORT / "sources.csv").open(encoding="utf-8", newline="") as source:
        return analyse(streams, csv.DictReader(source))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        print(json.dumps(replay(), indent=2, allow_nan=False))
    except (ValueError, KeyError, csv.Error, OSError) as error:
        parser.error(str(error))
