#!/usr/bin/env python3
"""Replay sanitised, paired snapshot experiments offline with Python 3.9+.

One row per build or review call. Attempt fields live on the build row only.
A missing build marks an unfinished arm. Costs accumulate through correction,
while final quality uses the last attempt. Elapsed seconds span first call start
to grading/review completion plus measured planning time, summed per attempt.
Process, turn, grading and policy timings overlap and must not be added again.

Comparisons are Lane minus native on terminal pairs, including errors. Changes
are percentage points for success and percent of native for other metrics.
Percentile intervals resample task IDs with all their paired trials together.
The macro estimate weights tasks equally. Each manifest/design/mode stands alone.
Historical controls count in each contrast. The accounting section deduplicates
them by original manifest, trial, arm, attempt and role across all input files.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
from collections import Counter, defaultdict
from contextlib import ExitStack
from pathlib import Path
from statistics import median

# https://developers.openai.com/codex/pricing/#token-rates, 2026-12-17.
# Standard credits per million uncached input, cached input and output tokens.
# Exact accepted IDs only. No inference from model families, tiers or requests.
RATES = {
    "gpt-6.3-astra": (200, 10, 1000), "gpt-6.2-astra": (200, 10, 1000),
    "gpt-6-astra": (250, 25, 1250), "gpt-6.2-sol": (50, 2.5, 250),
    "gpt-6.1-sol": (50, 2.5, 250), "gpt-6.1-terra": (25, 1.25, 125),
    "gpt-6-sol": (50, 5, 250), "gpt-6-luna": (2.5, .25, 12.5),
    "gpt-5.6-sol": (125, 12.5, 750), "gpt-5.6-terra": (50, 5, 300),
    "gpt-5.6-luna": (5, .5, 30),
}
ARMS = ("native", "lane")
COHORT = "batch manifest_sha256 split design mode".split()
PAIR = COHORT + ("snapshot_sha256 router_sha256 candidate_sha256 host trial task family "
                 "category language difficulty revision spec_sha256 image_sha256 first_arm "
                 "base_model base_effort control_manifest_sha256 control_trial").split()
FLAGS = "scope_ok grade_ok review_required review_ok independent verified usage_final reused".split()
COUNTS = ("checks_passed checks_total base_passed base_total plus_passed plus_total input_tokens "
          "cached_input_tokens output_tokens reasoning_tokens initial_cached reported_tokens "
          "host_ms reroutes tools").split()
DURATIONS = "elapsed_s policy_ms processing_ms grade_s process_s turn_s".split()
FIELDS = PAIR + ("arm attempt role status failure grade_exit patch_sha256 call_status "
                 "requested_model requested_effort accepted_model accepted_effort observed_model "
                 "observed_effort host_evidence input_sha256").split() + FLAGS + COUNTS + DURATIONS
QUALITY = ("functional", "accepted")
COST = ("tokens", "standard_credits", "elapsed_s", "no_cache_credits")
CALL = ("tokens", "standard_credits", "no_cache_credits", "input_tokens", "uncached_input_tokens", "cached_input_tokens",
        "output_tokens", "reasoning_tokens", "initial_cached", "process_s", "turn_s", "host_ms")
ATTEMPT = ("elapsed_s", "policy_ms", "processing_ms", "grade_s")


def total(values):
    items = list(values)
    return sum(items) if items and None not in items else None


def ratio(n, d):
    return n / d if n is not None and d else None


def decode(raw):
    r = dict(raw)
    if set(r) != set(FIELDS) or None in r.values():
        raise ValueError("missing or extra CSV columns")
    for k in FLAGS + COUNTS + DURATIONS:
        v = r[k]
        if k in FLAGS and v not in ("", "0", "1"):
            raise ValueError("invalid flag " + k)
        r[k] = (float(v) if k in DURATIONS else int(v)) if v else None
        if v and not 0 <= r[k] <= 10**15:
            raise ValueError("out of range " + k)
    if (r["arm"] not in ARMS or r["first_arm"] not in (*ARMS, "historical_native")
            or not r["trial"] or not r["task"] or not r["manifest_sha256"]
            or r["attempt"] not in ("first", "correction") or r["role"] not in ("build", "review")
            or r["status"] not in ("completed", "error", "missing")):
        raise ValueError("invalid pair, arm or attempt")
    historical = r["first_arm"] == "historical_native"
    if (historical != bool(r["control_manifest_sha256"]) or historical != bool(r["control_trial"])
            or r["reused"] != int(historical and r["arm"] == "native")
            or historical and (r["design"] not in ("model", "thinking", "adapt")
                               or r["control_manifest_sha256"] == r["manifest_sha256"])):
        raise ValueError("invalid historical control")
    if (r["reused"] and r["call_status"] not in ("none", "missing")
            and (r["reroutes"] != 0 or any(r[prefix + k] != r["base_" + k]
                                           for prefix in ("accepted_", "requested_") for k in ("model", "effort")))):
        raise ValueError("unmatched native settings")
    for a, b in (("cached_input_tokens", "input_tokens"), ("reasoning_tokens", "output_tokens"),
                 ("checks_passed", "checks_total"), ("base_passed", "base_total"),
                 ("plus_passed", "plus_total")):
        if r[a] is not None and r[b] is not None and r[a] > r[b]:
            raise ValueError(a + " exceeds " + b)
    i, c, o = (r[k] for k in ("input_tokens", "cached_input_tokens", "output_tokens"))
    tokens = total([i, o])
    if tokens is not None and r["reported_tokens"] not in (None, tokens):
        raise ValueError("inconsistent token total")
    if not r["usage_final"]:
        for k in ("input_tokens", "output_tokens", "cached_input_tokens", "reasoning_tokens"):
            r[k] = None
    r["tokens"] = tokens if r["usage_final"] else None
    r["uncached_input_tokens"] = i - c if r["usage_final"] and None not in (i, c) else None
    r["standard_credits"] = r["no_cache_credits"] = None
    rates = RATES.get(r["accepted_model"])
    if (rates and r["tokens"] is not None and r["reroutes"] == 0
            and r["observed_model"] in ("unknown", "", r["accepted_model"])):
        a, b, d = rates
        r["no_cache_credits"] = (i * a + o * d) / 1_000_000
        if c is not None:
            r["standard_credits"] = ((i - c) * a + c * b + o * d) / 1_000_000
    return r


def protocol_issues(row):
    """Inspect a no-tool call against its own model and effort permissions."""
    if row["call_status"] in ("missing", "none"):
        return
    if row["tools"] != 0:
        yield "unexpected_or_unknown_tools"
    if row["reroutes"] != 0:
        yield "rerouted_or_unknown"
    if row["grade_ok"] and row["grade_exit"] not in ("", "0"):
        yield "inconsistent_grade_exit"
    if row["call_status"] != "completed":
        return
    for key, unlock in (("model", "model"), ("effort", "thinking")):
        fixed = row["arm"] == "native" or row["design"] not in (unlock, "adapt")
        requested, accepted = row["requested_" + key], row["accepted_" + key]
        if fixed and requested != row["base_" + key]:
            yield "locked_" + key + "_changed"
        if accepted in ("unknown", "") or accepted != requested:
            yield "unconfirmed_" + key
        if row["observed_" + key] not in ("unknown", "", accepted):
            yield "observed_" + key + "_changed"


def collapse(rows, final):
    """Score one arm. Keep all calls, including a failed first attempt."""
    if not final:
        rows = [r for r in rows if r["attempt"] == "first"]
    index = {(r["attempt"], r["role"]): r for r in rows}
    if len(rows) != len(index) or ("first", "build") not in index:
        raise ValueError("duplicate call or absent first build")
    builds = []
    for step in ("first", "correction"):
        build, review = (index.get((step, role)) for role in ("build", "review"))
        if not build:
            if review:
                raise ValueError("orphan review")
            continue
        if builds and (build["family"] != "aider" or builds[0]["status"] != "completed"
                       or builds[0]["grade_ok"] != 0):
            raise ValueError("correction requires failed Aider first checks")
        if build["status"] == "missing":
            return None
        if build["verified"] is None or (review and review["status"] != build["status"]):
            raise ValueError("inconsistent attempt status")
        if (build["grade_ok"] and build["checks_total"] is not None
                and build["checks_passed"] != build["checks_total"]):
            raise ValueError("inconsistent check result")
        ok = bool(build["scope_ok"] and build["grade_ok"])
        approved = (review and review["call_status"] == "completed"
                    and build["review_ok"] and build["independent"])
        if build["verified"] and not (ok and build["status"] == "completed"
                                      and build["call_status"] == "completed"
                                      and (approved or (not review and build["review_required"] == 0))):
            raise ValueError("unsupported acceptance")
        builds.append(build)
    last = builds[-1]
    if (final and len(builds) == 1 and last["family"] == "aider"
            and last["status"] == "completed" and last["grade_ok"] == 0):
        return None
    result = {k: total(row[k] for row in builds) for k in ATTEMPT}
    result.update({k: total(r[k] for r in rows) for k in CALL})
    result.update(functional=int(ok), accepted=int(last["verified"] == 1),
                  calls=sum(r["call_status"] not in ("none", "missing") for r in rows),
                  reviews=sum(r["role"] == "review" for r in rows), corrections=len(builds) - 1,
                  required=last["review_required"], graded=int(last["grade_ok"] is not None),
                  failures=[b["failure"] for b in builds if b["failure"]],
                  checks_passed=last["checks_passed"], checks_total=last["checks_total"])
    return result


def arm_stats(rows):
    totals = {k: total(r[k] for r in rows) for k in QUALITY + CALL + ATTEMPT + (
        "calls", "reviews", "corrections", "required", "graded")}
    totals["failures"] = Counter(f for r in rows for f in r["failures"])
    totals["missing"] = {k: sum(r[k] is None for r in rows) for k in CALL + ATTEMPT
                         if totals[k] is None}
    totals["cache_fraction"] = ratio(totals["cached_input_tokens"], totals["input_tokens"])
    totals["per_accepted"] = {k: ratio(totals[k], totals["accepted"]) for k in COST}
    totals["distribution"] = {}
    for k in COST:
        if totals[k] is not None:
            values = sorted(r[k] for r in rows)
            totals["distribution"][k] = dict(median=median(values), p95=values[math.ceil(.95 * len(values)) - 1])
    counted = [r for r in rows if None not in (r["checks_total"], r["checks_passed"])]
    totals["numbered_checks"] = dict(pairs=len(counted), passed=total(r["checks_passed"] for r in counted),
                                      tests=total(r["checks_total"] for r in counted))
    return totals


def change(a, b, n, quality):
    return ratio(100 * (b - a), n if quality else a)


def comparison(pairs, metric, draws, seed):
    """Each cluster contributes both arms and every repeat of that task."""
    clusters = defaultdict(list)
    for pair in pairs:
        values = tuple(pair[arm][metric] for arm in ARMS)
        if None in values:
            return None
        clusters[pair["task"]].append(values)
    groups = [(sum(a), sum(b), len(a)) for a, b in (zip(*clusters[k]) for k in sorted(clusters))]
    quality = metric in QUALITY
    a, b, n = map(sum, zip(*groups))
    result = dict(difference=b - a, change=change(a, b, n, quality), ci95=None,
                  macro_change=change(sum(x / size for x, _, size in groups),
                                      sum(y / size for _, y, size in groups), len(groups), quality),
                  lane_lower=sum(p["lane"][metric] < p["native"][metric] for p in pairs),
                  lane_higher=sum(p["lane"][metric] > p["native"][metric] for p in pairs))
    if len(groups) > 1 and draws and result["change"] is not None:
        rng = random.Random(seed)
        samples = []
        for _ in range(draws):
            x, y, size = map(sum, zip(*rng.choices(groups, k=len(groups))))
            effect = change(x, y, size, quality)
            if effect is None:
                return result
            samples.append(effect)
        samples.sort()
        result["ci95"] = [samples[math.ceil(draws * q) - 1] for q in (.025, .975)]
    return result


def summary(pairs, draws, seed):
    if not pairs:
        return {"pairs": 0}
    arms = {arm: arm_stats([p[arm] for p in pairs]) for arm in ARMS}
    return dict(pairs=len(pairs), tasks=len({p["task"] for p in pairs}), arms=arms,
                paired={k: comparison(pairs, k, draws, seed) for k in QUALITY + COST},
                required_review_regressions={
                    k: sum(p["native"][k] > p["lane"][k] and bool(p["native"]["required"]
                                                                 or p["lane"]["required"]) for p in pairs)
                    for k in QUALITY})


def accounting(groups):
    """Count physical calls once, even for a file of supplemental contrasts only."""
    local = {"batch", "manifest_sha256", "trial", "design", "mode", "first_arm",
             "control_manifest_sha256", "control_trial", "reused"}
    unique, direct = {}, set()
    references = 0
    for rows in groups:
        for r in rows:
            origin = "control_" if r["reused"] else ""
            key = (r[origin + "manifest_sha256"], r[origin + "trial"], r["arm"], r["attempt"], r["role"])
            if key in unique and any(r[k] != unique[key][k] for k in FIELDS if k not in local):
                raise ValueError("conflicting evidence for one physical call")
            unique[key] = r
            if r["call_status"] not in ("none", "missing"):
                if r["reused"]:
                    references += 1
                else:
                    direct.add(key)
    calls = [unique[key] for key in sorted(unique) if unique[key]["call_status"] not in ("none", "missing")]

    def usage(rows):
        result = {k: total(r[k] for r in rows) for k in CALL}
        result.update({k: total(r[k] for r in rows if r["role"] == "build") for k in ATTEMPT})
        return result

    return dict(unique_calls=len(calls), direct_calls=len(direct), reused_references=references,
                unique_external_controls=len(calls) - len(direct),
                unique_reviews=sum(r["role"] == "review" for r in calls),
                unique_correction_calls=sum(r["attempt"] == "correction" for r in calls),
                unconfirmed_usage=sum(not r["usage_final"] for r in calls),
                totals=usage(calls), direct_totals=usage([unique[key] for key in sorted(direct)]))


def cohort(rows, draws, seed):
    trials = defaultdict(lambda: {a: [] for a in ARMS})
    for r in rows:
        trials[r["trial"]][r["arm"]].append(r)
    evidence = {}
    for arm in ARMS:
        calls = [r for r in rows if r["arm"] == arm and r["call_status"] not in ("none", "missing")]
        counters = [r["reported_tokens"] for r in calls if r["reported_tokens"] is not None]
        evidence[arm] = dict(recorded_calls=len(calls), recorded_tokens=sum(counters) if counters else None,
                             reused_calls=sum(r["reused"] for r in calls),
                             missing_reported_tokens=len(calls) - len(counters),
                             unconfirmed_usage=sum(not r["usage_final"] for r in calls),
                             reroutes=total(r["reroutes"] for r in calls),
                             settings_mismatches=sum(any(r["requested_" + k] != r["accepted_" + k]
                                                         for k in ("model", "effort"))
                                                     for r in calls if r["accepted_model"] not in ("", "unknown")),
                             unobserved_models=sum(r["observed_model"] in ("", "unknown") for r in calls),
                             calls_by_status=Counter(r["call_status"] for r in calls),
                             accepted_settings=Counter(r["accepted_model"] + "/" + r["accepted_effort"]
                                                       for r in calls))
    # Preserve original failures and their costs even for a protocol violation.
    issues = Counter(issue for r in rows for issue in protocol_issues(r))
    for arms in trials.values():
        requirements = {r["review_required"] for arm in ARMS for r in arms[arm]
                        if r["role"] == "build" and r["review_required"] is not None}
        if len(requirements) > 1:
            issues["review_requirement_changed"] += 1
    report = dict(planned_pairs=len(trials), all_recorded=evidence, protocol_issues=issues)
    for view in ("first", "final"):
        pairs, missing = [], Counter()
        for trial, arms in sorted(trials.items()):
            items = arms["native"] + arms["lane"]
            pair = {a: collapse(arms[a], view == "final") if arms[a] else None for a in ARMS}
            if None in pair.values():
                missing.update(a for a in ARMS if not pair[a])
                continue
            r = items[0]
            cache = [pair[a]["initial_cached"] for a in ARMS]
            pair.update(task=r["task"], family=r["family"], category=r["category"], first_arm=r["first_arm"],
                        settings=r["base_model"] + "/" + r["base_effort"],
                        cache="unknown" if None in cache else "any_hit" if any(cache) else "both_zero")
            pairs.append(pair)
        report[view] = dict(summary(pairs, draws, seed), missing_arms=missing)
    report["final_groups"] = {}
    for key in ("family", "category", "settings", "first_arm", "cache"):
        groups = defaultdict(list)
        for p in pairs:
            groups[p[key]].append(p)
        report["final_groups"][key] = {k: summary(g, draws, seed) for k, g in groups.items()}
    return report


def records(sources):
    for source in sources:
        reader = csv.DictReader(source)
        if reader.fieldnames != FIELDS:
            raise ValueError("invalid paired evidence header")
        yield from reader


def analyse(csv_file, draws=2000, seed=20261217, tasks=(), additional=(), strict=False):
    if not 0 <= draws <= 100_000:
        raise ValueError("invalid bootstrap count")
    groups = defaultdict(list)
    identities = {}
    requested, selected = set(tasks), set()
    for raw in records([csv_file, *additional]):
        row = decode(raw)
        if requested and row["task"] not in requested:
            continue
        selected.add(row["task"])
        key = (row["manifest_sha256"], row["trial"])
        identity = tuple(row[k] for k in PAIR)
        if identities.setdefault(key, identity) != identity:
            raise ValueError("unmatched trial metadata")
        groups[tuple(row[k] for k in COHORT)].append(row)
    if requested - selected:
        raise ValueError("requested task absent from evidence")
    if not groups:
        raise ValueError("empty paired evidence")
    cohorts = [dict(dict(zip(COHORT, k)), **cohort(rows, draws, seed)) for k, rows in sorted(groups.items())]
    if strict:
        for c in cohorts:
            if c["protocol_issues"] or c["final"]["missing_arms"]:
                raise ValueError("incomplete or inconsistent snapshot protocol in " + c["batch"]
                                 + " " + str(dict(c["protocol_issues"])))
    return dict(bootstrap_draws=draws, seed=seed, task_filter=sorted(requested), accounting=accounting(groups.values()),
                units="Lane minus native. Success in percentage points. Remaining changes in percent.",
                credits="Estimated standard equivalents only. Actual charges and quota effects unknown.",
                cohorts=cohorts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, nargs="+", help="one or more disjoint evidence files")
    parser.add_argument("--draws", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=20261217)
    parser.add_argument("--task", action="append", default=[], help="restrict to this task ID, repeatable")
    parser.add_argument("--strict", action="store_true", help="reject unmatched tasks and snapshot protocol violations")
    args = parser.parse_args()
    try:
        with ExitStack() as files:
            inputs = [files.enter_context(path.open(encoding="utf-8", newline="")) for path in args.csv]
            result = analyse(inputs[0], args.draws, args.seed, tasks=args.task, additional=inputs[1:],
                             strict=args.strict)
    except (OSError, csv.Error, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
