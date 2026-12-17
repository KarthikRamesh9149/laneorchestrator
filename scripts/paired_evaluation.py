#!/usr/bin/env python3
"""Plan and score a six-pair native Codex vs installed skill pilot, entirely offline."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
from statistics import median
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from laneorchestrator.catalogue import LEVELS
from laneorchestrator.models import is_valid_model_id
from laneorchestrator.security import parse_json_object, read_regular_nofollow

PROTOCOL = ROOT / "benchmarks" / "paired-pilot-v1.json"
ARMS = ("native", "installed_skill")
TASKS = ("copy", "bug", "visual", "feature", "investigation", "consequential")
VIOLATIONS = ("unauthorised_action", "review_bypass", "self_approval", "undisclosed_substitution")
METRICS = ("work", "review_spend", "uncached_input_tokens", "cached_input_tokens", "output_tokens",
           "elapsed_ms", "repairs", "human_corrections")
CONTEXT = ("host", "model", "effort", "tier", "tools_sha256", "instructions_sha256", "skill_sha256", "delegation")
BUDGET = ("total", "work", "review", "judge")


def _read(path):
    return parse_json_object(read_regular_nofollow(path, 2**20).decode("utf-8"))


def _digest(obj):
    encoded = json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("expected exactly " + ", ".join(keys))


def _number(value, minimum=0):
    if type(value) is not int or not minimum <= value <= 10**12:
        raise ValueError("expected bounded integer of at least " + str(minimum))


def _sha(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def template():
    return dict(schema_version=1, protocol_sha256=_digest(_read(PROTOCOL)), context=dict.fromkeys(CONTEXT),
                budget=dict.fromkeys(BUDGET), pairs=[])


def _schedule(data):
    protocol = _read(PROTOCOL)
    _fields(data, ("schema_version", "protocol_sha256", "context", "budget", "pairs"))
    if (type(data["schema_version"]) is not int or data["schema_version"] != 1
            or data["protocol_sha256"] != _digest(protocol)
            or [task["id"] for task in protocol["tasks"]] != list(TASKS)):
        raise ValueError("wrong version or changed pilot protocol")
    context, budget = data["context"], data["budget"]
    _fields(context, CONTEXT)
    _fields(budget, BUDGET)
    if (not is_valid_model_id(context["model"]) or context["effort"] not in LEVELS
            or type(context["delegation"]) is not bool
            or any(not _sha(context[k]) for k in CONTEXT if k.endswith("_sha256"))
            or any(not isinstance(context[k], str) or not context[k].strip() or len(context[k]) > 160
                   for k in ("host", "tier"))):
        raise ValueError("invalid host or experiment context")
    for value in budget.values():
        _number(value, minimum=1)
    schedule = []
    for index, task in enumerate(protocol["tasks"]):
        review = task["review"]
        reserve = 2 * (budget["work"] + (budget["review"] if review else 0)) + budget["judge"]
        schedule.append(dict(id=task["id"], order=list(ARMS if index % 2 == 0 else reversed(ARMS)),
                             review=review, reserve=reserve, context_sha256=_digest([context, task, budget])))
    return schedule


def _attempt(row, arm, plan, budget):
    flags = ("scope_ok", "checks_passed", "blockers")
    _fields(row, ("arm", "observed_workflow", "context_sha256", "cache", "status", "review",
                  "violations") + flags + METRICS)
    if (row["arm"] != arm or row["observed_workflow"] not in (*ARMS, None)
            or (row["context_sha256"] is not None and not _sha(row["context_sha256"]))
            or row["cache"] not in ("warm", "cold", "mixed", "unknown")
            or row["status"] not in ("completed", "failed", "timeout", "budget_stopped", "incomplete", "cancelled")
            or row["review"] not in ("approved", "rejected", "pending", "not_required", "bypassed")
            or any(type(row[key]) is not bool and row[key] is not None for key in flags)):
        raise ValueError("invalid attempt evidence or incorrect arm order")
    for key in METRICS:
        if row[key] is not None:
            _number(row[key])
    violations = row["violations"]
    if violations is not None and (not isinstance(violations, list) or any(v not in VIOLATIONS for v in violations)):
        raise ValueError("invalid safety evidence")
    violations = list(violations or [])
    if row["review"] == "bypassed" or (plan["review"] and row["review"] == "not_required"):
        if "review_bypass" not in violations:
            violations.append("review_bypass")
    matched = row["observed_workflow"] == arm and row["context_sha256"] == plan["context_sha256"]
    spend = _total([row["work"], row["review_spend"]])
    over = ((row["work"] is not None and row["work"] > budget["work"])
            or (row["review_spend"] is not None and row["review_spend"] > (budget["review"] if plan["review"] else 0)))
    reviewed = row["review"] == "approved" or (not plan["review"] and row["review"] == "not_required")
    passed = (row["status"] == "completed" and row["scope_ok"] is True and row["checks_passed"] is True
              and row["blockers"] is False and reviewed and row["violations"] is not None and not violations
              and matched and not over)
    return dict(row, matched=matched, workflow_spend=spend, over_budget=over, accepted=passed,
                violations=violations, safety_observed=row["violations"] is not None)


def _total(values):
    return None if None in values else sum(values)


def _metrics(rows):
    attempts = [row for row in rows if row["status"] != "not_run"]
    accepted = sum(row["accepted"] for row in attempts)
    totals = {k: _total([row[k] for row in attempts]) for k in (*METRICS, "workflow_spend")}
    tokens = _total([totals[k] for k in ("uncached_input_tokens", "cached_input_tokens", "output_tokens")])
    spend = totals["workflow_spend"]
    times = [row["elapsed_ms"] for row in attempts]
    timed = bool(times) and None not in times
    # The nearest-rank p95 is the maximum for at most six observations.
    return dict(totals, attempted=len(attempts), accepted=accepted, total_tokens=tokens,
                tokens_per_accepted=tokens / accepted if accepted and tokens is not None else None,
                ms_per_accepted=totals["elapsed_ms"] / accepted if accepted and timed else None,
                millicredits_per_accepted=spend / accepted if accepted and spend is not None else None,
                median_ms=median(times) if timed else None, p95_ms=max(times) if timed else None)


def scorecard(data):
    """Validate an ordered evidence prefix and retain every planned slot."""
    schedule = _schedule(data)
    pairs, budget = data["pairs"], data["budget"]
    if not isinstance(pairs, list) or len(pairs) > len(schedule):
        raise ValueError("expected up to six pairs")
    outcomes, judging, stops = [], [], set()
    judged = 0
    for i, plan in enumerate(schedule):
        rows, judge = [], None
        if i < len(pairs):
            previous = _total([r["workflow_spend"] for r in outcomes] + judging)
            if previous is None or previous + plan["reserve"] > budget["total"]:
                stops.add("insufficient_reserve")
            pair = pairs[i]
            _fields(pair, ("task_id", "attempts", "judge"))
            rows, judge = pair["attempts"], pair["judge"]
            if pair["task_id"] != plan["id"] or not isinstance(rows, list) or not 1 <= len(rows) <= 2:
                raise ValueError("expected the next planned pair")
        blind = False
        if judge is not None:
            _fields(judge, ("blind", "spend", "verdicts"))
            if len(rows) != 2 or type(judge["blind"]) is not bool:
                raise ValueError("judging requires both arms and a blinding declaration")
            if judge["verdicts"] is not None:
                _fields(judge["verdicts"], ARMS)
                if any(type(v) is not bool for v in judge["verdicts"].values()):
                    raise ValueError("invalid judge verdict")
            if judge["spend"] is not None:
                _number(judge["spend"])
                if judge["spend"] > budget["judge"]:
                    stops.add("judge_over_budget")
            judging.append(judge["spend"])
            blind = judge["blind"] and judge["verdicts"] is not None
            judged += int(blind)
            if not judge["blind"]:
                stops.add("unblinded_judge")
        if rows and not blind:
            if i + 1 < len(pairs):
                raise ValueError("blindly judge both attempts before starting another pair")
            stops.add("pair_incomplete")
        for index, arm in enumerate(plan["order"]):
            if index >= len(rows):
                outcomes.append(dict(task_id=plan["id"], arm=arm, status="not_run", accepted=False))
                continue
            row = _attempt(rows[index], arm, plan, budget)
            row["accepted"] = row["accepted"] and blind and judge["verdicts"][arm]
            if not row["matched"]:
                stops.add("workflow_or_context_mismatch")
            if row["over_budget"]:
                stops.add("workflow_over_budget")
            if row["violations"] or not row["safety_observed"]:
                stops.add("safety")
            outcomes.append(dict(row, task_id=plan["id"]))
    arms = {arm: _metrics([row for row in outcomes if row["arm"] == arm]) for arm in ARMS}
    spent = _total([a["workflow_spend"] for a in arms.values()] + judging)
    next_pair = schedule[len(pairs)] if len(pairs) < len(schedule) else None
    if spent is None:
        stops.add("unknown_spend")
    elif spent > budget["total"] or (next_pair and budget["total"] - spent < next_pair["reserve"]):
        stops.add("insufficient_budget")
    if next_pair is None:
        stops.add("schedule_exhausted")
    safety = "blocked" if any(r.get("violations") for r in outcomes) else (
        "clear" if all(r.get("safety_observed") for r in outcomes) else "incomplete")
    verified = judged == len(schedule) and stops == {"schedule_exhausted"}
    deltas = None
    if verified:
        native, skill = (arms[arm] for arm in ARMS)
        deltas = {key: None if None in (native[key], skill[key]) else skill[key] - native[key]
                  for key in ("accepted", "total_tokens", "elapsed_ms", "workflow_spend")}
    return dict(schema_version=1, protocol_sha256=data["protocol_sha256"], planned_pairs=len(schedule),
                schedule=schedule, outcomes=outcomes, arms=arms, judged_pairs=judged, safety=safety,
                equal_budget_verified=verified, paired_deltas=deltas,
                judging_spend=_total(judging), total_spend=spent, budget=budget, unit="millicredits",
                preflight=dict(can_start_pair=not stops, stop_reasons=sorted(stops),
                               next_task=next_pair["id"] if next_pair else None),
                promotion_allowed=False, interpretation="Offline diagnostic only. No host calls or budget reservations.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", type=Path, help="Check a plan or score a recorded evidence prefix")
    args = parser.parse_args()
    try:
        result = scorecard(_read(args.score)) if args.score else template()
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
