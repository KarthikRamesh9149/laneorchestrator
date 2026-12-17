"""Transactional, local admission for host-controlled launches. See docs/ledger.md."""
from collections import Counter
from contextlib import closing, contextmanager, ExitStack
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import time

from .config import ensure_private_directory
from .host import _thread_namespace
from .models import is_valid_model_id
from .security import (SecurityError, close_private_lock, create_private_file_at_locked,
                       open_owned_directory_nofollow, open_parent_directory_nofollow,
                       open_private_lock_at, private_temporary_name, validate_destination_at)
from .usage import COUNTERS, IDENTIFIER, _integer, counted_output, validate_counters


LIMITS = dict(max_calls=8, max_concurrent=2, max_retries=1, max_tokens=None,
              max_microcredits=None, deadline_ms=None, hard_cap_required=False, require_coordinator=False)
COSTS = ("tokens", "microcredits")
CHECKS = ("verification", "review")
ACTIVE = ("reserved", "running", "unresolved")
FINAL = ("completed", "failed", "cancelled")
_SIDECARS = ("-journal", "-wal", "-shm")


class _MissingLedger(ValueError):
    """No task state exists. Unsafe or unreadable state is a separate error."""


def _now():
    return time.time_ns() // 1_000_000


def _fields(value, required=(), optional=()):
    if (not isinstance(value, dict) or set(required) - set(value)
            or set(value) - set(required) - set(optional)):
        raise ValueError("missing or unsupported ledger fields")


def _identifier(value):
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value) or value in (".", ".."):
        raise ValueError("expected a short opaque identifier")
    return value


def _settings(value, requested=False):
    _fields(value, ("model",), ("effort",))
    if not is_valid_model_id(value["model"]):
        raise ValueError("invalid model identifier")
    if requested or value.get("effort") is not None:
        _identifier(value.get("effort"))


def _validate_reserve(data, init):
    common = ("limits", "holds", "critical_path_ms", "review_required", "hard_cap_confirmed", "launch_limit")
    if init:
        _fields(data, optional=(*common, "reopen_checks"))
        if type(data.get("reopen_checks", False)) is not bool:
            raise ValueError("reopen_checks must be boolean")
    else:
        _validate_launch(data, common)
    for flag in ("review_required", "hard_cap_confirmed"):
        if type(data.get(flag, False)) is not bool:
            raise ValueError("ledger flags must be boolean")
    if "launch_limit" in data:
        _integer(data["launch_limit"], "launch_limit", 1000)
    if "critical_path_ms" in data:
        _integer(data["critical_path_ms"], "critical_path_ms")
    _fields(data.get("limits", {}), optional=LIMITS)
    maximum = dict(max_calls=8, max_concurrent=2, max_retries=2, deadline_ms=10**15)
    for key, value in data.get("limits", {}).items():
        if LIMITS[key] is None and value is None:
            continue
        if key in ("hard_cap_required", "require_coordinator"):
            if type(value) is not bool:
                raise ValueError(key + " must be boolean")
        else:
            _integer(value, key, maximum.get(key, 10**12))
    _fields(data.get("holds", {}), optional=CHECKS)
    for stage, cost in [(None, data.get("estimate", {})), *data.get("holds", {}).items()]:
        _fields(cost, ("calls",) if stage else (), COSTS)
        if stage:
            _integer(cost["calls"], "calls", 1)
        for key in COSTS:
            if cost.get(key) is not None:
                _integer(cost[key], key)


def _validate_launch(data, common):
    _fields(data, ("launch_id", "assignment", "stage", "requested"),
            ("parent", "agent", "estimate", "retry_reason", "card_id", "host_fingerprint",
             "diff_id", "verification_complete", "assignment_digest", *common))
    if data["stage"] not in ("coordinator", "worker", *CHECKS):
        raise ValueError("invalid launch stage")
    for key in ("launch_id", "assignment", "parent", "agent", "retry_reason"):
        if key in data:
            _identifier(data[key])
    _settings(data["requested"], requested=True)
    if type(data.get("verification_complete", False)) is not bool:
        raise ValueError("verification_complete must be boolean")
    if ("diff_id" in data or "verification_complete" in data) and data["stage"] != "review":
        raise ValueError("review-only fields on another stage")
    for name in ("card_id", "host_fingerprint", "diff_id", "assignment_digest"):
        if name in data and (not isinstance(data[name], str) or not re.fullmatch("[0-9a-f]{64}", data[name])):
            raise ValueError("expected a lowercase SHA-256 digest")


def _validate_event(data, operation, task):
    _fields(data, ("launch_id", "status"),
            ("usage", "accepted", "observed", "aggregate", "mismatch", "host_thread"))
    _identifier(data["launch_id"])
    if data["status"] not in (FINAL if operation == "settle" else (*FINAL, "running", "unresolved")):
        raise ValueError("invalid event status")
    for name in ("accepted", "observed"):
        if data.get(name) is not None:
            _settings(data[name])
    if data.get("usage") is not None:
        validate_counters(data["usage"])
    if any(type(data.get(flag, False)) is not bool for flag in ("aggregate", "mismatch")):
        raise ValueError("aggregate and mismatch must be boolean")
    if "host_thread" in data:
        thread = data["host_thread"]
        _fields(thread, ("scope", "namespace", "digest", "fresh"), ("turn_digest",))
        if (thread["scope"] not in ("session", "task") or type(thread["fresh"]) is not bool
                or any(not isinstance(thread[k], str) or not re.fullmatch("[0-9a-f]{64}", thread[k])
                       for k in ("namespace", "digest", "turn_digest") if k in thread)
                or (thread["scope"] == "task" and thread["namespace"] != _thread_namespace(task))):
            raise ValueError("invalid or foreign host thread receipt")


def _check_identity(folder, parent, name, info):
    fd = open_parent_directory_nofollow(folder)
    try:
        current = validate_destination_at(fd, name)
        if (not os.path.samestat(os.fstat(parent), os.fstat(fd)) or current is None
                or info is None or not os.path.samestat(info, current)):
            raise ValueError("ledger changed during operation")
        return current
    finally:
        os.close(fd)


@contextmanager
def _transaction(folder, parent, name, info):
    for suffix in ("", *_SIDECARS):
        entry = validate_destination_at(parent, name + suffix)
        if entry is not None and (stat.S_IMODE(entry.st_mode) != 0o600 or entry.st_size > 1024*1024):
            raise ValueError("unsafe ledger permissions or size")
    _check_identity(folder, parent, name, info)
    uri = (folder / name).as_uri() + "?mode=rw"
    with closing(sqlite3.connect(uri, uri=True, isolation_level=None)) as db:
        _check_identity(folder, parent, name, info)
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA synchronous=FULL")
        db.execute("BEGIN IMMEDIATE")
        yield db
        _check_identity(folder, parent, name, info)
        db.commit()


def _bootstrap(folder, parent, name):
    """Publish only a fully committed schema, under the private directory lock."""
    temporary = private_temporary_name(name)
    create_private_file_at_locked(parent, temporary, b"")
    info = validate_destination_at(parent, temporary)
    published = False
    try:
        if any(validate_destination_at(parent, temporary + s) is not None for s in _SIDECARS):
            raise ValueError("unexpected ledger sidecar")
        with _transaction(folder, parent, temporary, info) as db:
            db.execute("CREATE TABLE policy (id INTEGER PRIMARY KEY CHECK(id=1), settings TEXT NOT NULL)")
            db.execute("CREATE TABLE launches (id TEXT PRIMARY KEY, record TEXT NOT NULL)")
        info = _check_identity(folder, parent, temporary, info)
        if (not info.st_size or any(validate_destination_at(parent, temporary + s) is not None for s in _SIDECARS)
                or any(validate_destination_at(parent, name + s) is not None for s in ("", *_SIDECARS))):
            raise ValueError("ledger or sidecar appeared before publication")
        os.replace(temporary, name, src_dir_fd=parent, dst_dir_fd=parent)
        published = True
        os.fsync(parent)
        return info
    finally:
        if not published:
            current = validate_destination_at(parent, temporary)
            if current is not None and info is not None and os.path.samestat(current, info):
                os.unlink(temporary, dir_fd=parent)
                os.fsync(parent)


@contextmanager
def _database(root, task, create):
    """Keep the private directory lock through both SQLite open and commit."""
    folder = Path(root) / "ledgers"
    if create:
        ensure_private_directory(root)
        ensure_private_directory(folder)
    name = hashlib.sha256(task.encode("ascii")).hexdigest() + ".sqlite3"
    with ExitStack() as resources:
        try:
            if not create:
                # Match the creation path's ownership checks without creating
                # state, a lock or a database just to inspect an unknown task.
                os.close(open_owned_directory_nofollow(Path(root).parent))
                os.close(open_parent_directory_nofollow(Path(root)))
            parent = open_parent_directory_nofollow(folder)
        except SecurityError as error:
            if not create and isinstance(error.__cause__, FileNotFoundError):
                raise _MissingLedger("unknown task ledger") from error
            raise
        resources.callback(os.close, parent)
        if not create and validate_destination_at(parent, name) is None:
            raise _MissingLedger("unknown task ledger")
        resources.callback(close_private_lock, open_private_lock_at(parent))
        info = validate_destination_at(parent, name)
        if info is None:
            if not create:
                raise _MissingLedger("unknown task ledger")
            info = _bootstrap(folder, parent, name)
        elif not info.st_size:
            raise ValueError("existing task ledger is empty")
        cleanup = {}
        with _transaction(folder, parent, name, info) as db:
            yield db, cleanup
        # A committed close survives interruption between the transaction and
        # unlink. The private lock remains held through both operations.
        if cleanup.get("remove"):
            _check_identity(folder, parent, name, info)
            if any(validate_destination_at(parent, name + s) is not None for s in _SIDECARS):
                raise ValueError("ledger sidecar still present after close")
            os.unlink(name, dir_fd=parent)
            os.fsync(parent)


def _measured(row):
    """Only exclusive counters can be attributed to an individual launch."""
    usage = {} if row["aggregate"] else row["usage"] or {}
    output, complete = counted_output(usage)
    tokens = None
    if any(usage.get(key) is not None for key in
           ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_tokens")):
        # A subset proves a minimum even if its parent is missing. counted_output
        # already adds separate reasoning. Otherwise the two counts can overlap.
        inputs = usage.get("input_tokens") or usage.get("cached_input_tokens") or 0
        tokens = inputs + max(output, usage.get("reasoning_tokens") or 0)
    amounts = dict(tokens=tokens, microcredits=usage.get("microcredits"))
    known = dict(tokens=complete and usage.get("input_tokens") is not None,
                 microcredits=amounts["microcredits"] is not None)
    return usage, amounts, known


def _elapsed(launches, now):
    """Wall span, including gaps and counting concurrent intervals once."""
    if not launches:
        return 0
    end = max(row.get("finished_ms", now) for row in launches)
    return max(0, end - min(row["reserved_ms"] for row in launches))


def _usage_unknown(row, known):
    if row["status"] in FINAL:
        return not known or not row["final_usage"]
    # An untouched reservation can rely on its allowance. Once evidence
    # arrives, a missing or overlapping measurement cannot certify headroom.
    return (row["aggregate"] or row.get("usage_gap", False)
            or (row["usage"] is not None and not known))


def _review_identity_issue(review, prior, owners):
    """Check the entire recorded history, including failed and superseded attempts."""
    thread = review.get("host_thread")
    if thread is None:
        # Legacy and fully manual clients supply their own independence attestation.
        return "review_thread_missing" if owners or any("host_thread" in row for row in prior) else None
    if owners:
        if thread["scope"] != "task":
            return "review_thread_scope_mismatch"
        if thread["digest"] in owners:
            return "review_thread_reused"
    for row in prior:
        other = row.get("host_thread")
        if other is None:
            return "review_thread_history_incomplete"
        if (other["scope"], other["namespace"]) != (thread["scope"], thread["namespace"]):
            return "review_thread_scope_mismatch"
        if other["digest"] == thread["digest"]:
            return "review_thread_reused"
    return None if thread["fresh"] else "review_thread_not_fresh"


def _snapshot(launches, limits, holds, now=None, *, owners=()):
    """Project a complete bounded task ledger from at most eight snapshots."""
    remaining = dict(holds)
    totals = dict.fromkeys(COUNTERS, 0)
    coverage = dict.fromkeys(COUNTERS, 0)
    observed, reserved, unknown = (dict.fromkeys(COSTS, 0) for _ in range(3))
    active = 0
    reports = []
    for row in launches:
        if row["stage"] == "review" and row["status"] == "completed":
            issue = _review_identity_issue(row, reports, owners)
            if issue:
                # This is a projection. Late reconciliation can supply missing
                # receipts, but can never change an existing thread binding.
                row = dict(row, review_identity_issue=issue)
        reports.append(row)
        pending = row["status"] in ACTIVE
        active += int(pending)
        if row["stage"] == "worker":
            remaining = dict(holds)
        elif row["stage"] in CHECKS and row["stage"] in holds:
            remaining[row["stage"]] = holds[row["stage"]]
        if not row.get("invalidated"):
            if row.get("verification_complete") and remaining.get("verification", {}).get("calls") == 0:
                remaining.pop("verification")
            if pending or (row["status"] == "completed" and not row.get("review_identity_issue")):
                remaining.pop(row["stage"], None)
        usage, amounts, known = _measured(row)
        for key in COUNTERS:
            totals[key] += usage.get(key) or 0
            coverage[key] += int(usage.get(key) is not None and row["final_usage"])
        for key in COSTS:
            amount = amounts[key] or 0
            observed[key] += amount
            if pending:
                reserved[key] += max(0, (row["estimate"].get(key) or 0) - amount)
            if _usage_unknown(row, known[key]):
                unknown[key] += 1

    available = {"calls": limits["max_calls"] - len(launches) - sum(h["calls"] for h in remaining.values())}
    for key in COSTS:
        cap = limits["max_" + key]
        held = sum(h.get(key) or 0 for h in remaining.values())
        available[key] = None if cap is None or unknown[key] else cap - observed[key] - reserved[key] - held
    return dict(calls=len(launches), active=active, limits=limits, remaining_holds=remaining,
                observed=observed, reserved=reserved, available=available, unknown=unknown,
                totals=totals, counter_coverage=coverage, elapsed_ms=_elapsed(launches, _now() if now is None else now),
                launches=reports)


def _attempt_key(row, holds):
    """A held check is one task obligation, even if the host renames it."""
    stage = row["stage"]
    return (stage, None if holds.get(stage, {}).get("calls") else row["assignment"])


def _hold_blockers(remaining, limits, launches):
    reasons = []
    for stage, hold in remaining.items():
        if not hold["calls"]:
            continue
        if not limits["max_concurrent"]:
            reasons.append(stage + "_capacity_required")
        if sum(r["stage"] == stage for r in launches) > limits["max_retries"]:
            reasons.append(stage + "_retry_limit")
    return reasons


def _attempt_report(row, attempt, now):
    issues = []
    if row["status"] == "reserved":
        issues.append("confirm_dispatch")
    if row["status"] == "unresolved":
        issues.append("unresolved_launch")
    if row["aggregate"]:
        issues.append("exclusive_usage_required")
    if row.get("usage_gap"):
        issues.append("usage_gap")
    if row["mismatch"]:
        issues.append("settings_mismatch")
    if row.get("review_identity_issue"):
        issues.append(row["review_identity_issue"])
    if row.get("children_outstanding"):
        issues.append("coordinator_ended_early")
    known = _measured(row)[2]
    issues.extend(key + "_usage_unknown" for key in COSTS if _usage_unknown(row, known[key]))
    return dict(attempt=attempt, elapsed_ms=_elapsed([row], now), issues=issues,
                last_update_age_ms=max(0, now - row["updated_ms"]) if row["status"] in ACTIVE else None,
                mismatch_sources=row.get("mismatch_sources", ["unknown"] if row["mismatch"] else []))


def _group_report(rows, attempts, now):
    """An incomplete subtotal must never appear as a final spend or estimate."""
    measured = [_measured(row) for row in rows]
    estimated, estimate_coverage, subtotal, final, final_coverage = {}, {}, {}, {}, {}
    for key in COSTS:
        estimates = [r["estimate"][key] for r in rows if r["estimate"].get(key) is not None]
        estimate_coverage[key] = len(estimates)
        estimated[key] = sum(estimates) if rows and len(estimates) == len(rows) else None
        values = [amounts[key] for _, amounts, _ in measured if amounts[key] is not None]
        subtotal[key] = sum(values) if values else None
        final_coverage[key] = sum(row["final_usage"] and known[key]
                                  for row, (_, _, known) in zip(rows, measured))
        final[key] = subtotal[key] if final_coverage[key] == len(rows) else None
    counters = {}
    for key in COUNTERS:
        values = [usage[key] for row, (usage, _, _) in zip(rows, measured)
                  if row["final_usage"] and usage.get(key) is not None]
        counters[key] = sum(values) if rows and len(values) == len(rows) else None
    return dict(calls=len(rows), retries=sum(attempts[r["launch_id"]]["attempt"] > 1 for r in rows),
                statuses=dict(Counter(r["status"] for r in rows)), elapsed_ms=_elapsed(rows, now),
                estimated=estimated, estimate_coverage=estimate_coverage, known_subtotal=subtotal,
                final=final, final_coverage=final_coverage, counters=counters,
                mismatches=sum(r["mismatch"] for r in rows),
                runtime_unconfirmed=sum(not (r["observed"] or {}).get("effort") for r in rows))


def _accounting(snapshot, holds, now):
    """Produce privacy-bounded reporting without persisting any extra history."""
    stages, agents, attempts = {}, {}, {}
    counts = Counter()
    latest = {_attempt_key(row, holds): row["launch_id"] for row in snapshot["launches"]}
    for row in snapshot["launches"]:
        stages.setdefault(row["stage"], []).append(row)
        agents.setdefault(row.get("agent"), []).append(row)
        key = _attempt_key(row, holds)
        counts[key] += 1
        attempts[row["launch_id"]] = dict(_attempt_report(row, counts[key], now),
                                         latest=latest[key] == row["launch_id"])
    limits = snapshot["limits"]
    deadline = limits["deadline_ms"]
    retries = [r for r in snapshot["launches"] if attempts[r["launch_id"]]["attempt"] > 1]
    return dict(source="host_supplied_exclusive_launches",
                task=_group_report(snapshot["launches"], attempts, now),
                by_stage={stage: _group_report(rows, attempts, now) for stage, rows in stages.items()},
                by_agent=[dict(agent=agent, **_group_report(rows, attempts, now)) for agent, rows in agents.items()],
                retry_usage=_group_report(retries, attempts, now) if retries else None,
                attempts=attempts, deadline_remaining_ms=None if deadline is None else deadline - now,
                hold_blockers=_hold_blockers(snapshot["remaining_holds"], limits, snapshot["launches"]),
                shortfall={key: -value for key, value in snapshot["available"].items()
                           if value is not None and value < 0},
                over_budget=[key for key in COSTS if limits["max_" + key] is not None
                             and snapshot["observed"][key] > limits["max_" + key]])


def status_summary(status):
    """Project a single status read. Free slots are arithmetic, never admission."""
    if not status["policy_admitted"]:
        raise ValueError("task has no admitted policy")
    report = status["accounting"]
    task = report["task"]
    limits = status["limits"]
    children = [row["stage"] for row in status["launches"]
                if row["stage"] != "coordinator" and row["status"] in ACTIVE]
    checks = sum(stage in CHECKS for stage in children)
    issues = Counter(issue for attempt in report["attempts"].values() for issue in attempt["issues"])
    issues.update(report["hold_blockers"])
    if limits["require_coordinator"] and not any(r["stage"] == "coordinator" for r in status["launches"]):
        issues["coordinator_required"] = 1
    issues.update(key + "_shortfall" for key in report["shortfall"])
    issues.update(key + "_over_budget" for key in report["over_budget"])
    deadline = report["deadline_remaining_ms"]
    if deadline is not None and deadline <= 0:
        issues["deadline"] = 1
    if checks:
        issues["check_active"] = checks
    counters = task["counters"]
    inputs, cached = counters["input_tokens"], counters["cached_input_tokens"]
    tokens = task["final"]["tokens"]
    return dict(view="task_status", closed=status["closed"], calls=status["calls"],
                accounting_scope=status["accounting_scope"],
                launch_limit=status["launch_limit"], active=status["active"],
                active_children=len(children), active_checks=checks,
                free_slots=max(0, limits["max_concurrent"] - len(children)),
                hard_cap_required=limits["hard_cap_required"], deadline_remaining_ms=deadline,
                capped=[k for k in COSTS if limits["max_" + k] is not None],
                available=status["available"], remaining_holds=status["remaining_holds"],
                retry_limit=limits["max_retries"], retries=task["retries"], statuses=task["statuses"],
                runtime_unconfirmed=task["runtime_unconfirmed"], elapsed_ms=task["elapsed_ms"],
                final=task["final"], cached_input_tokens=cached, reasoning_tokens=counters["reasoning_tokens"],
                uncached_input_tokens=inputs - cached if inputs is not None and cached is not None else None,
                counted_output_tokens=tokens - inputs if tokens is not None and inputs is not None else None,
                issues=dict(issues))


def _launch_reasons(data, launches, limits, holds):
    reasons = []
    stage, assignment = data["stage"], data["assignment"]
    key = _attempt_key(data, holds)
    previous = [r for r in launches if _attempt_key(r, holds) == key]
    if any(r["launch_id"] == data["launch_id"] for r in launches):
        reasons.append("duplicate_launch")
    if any(r["status"] in ACTIVE for r in previous):
        reasons.append("assignment_active")
    if any(r["stage"] != stage and r["assignment"] == assignment for r in launches):
        raise ValueError("assignment stage changed")
    if "parent" in data and (stage == "coordinator" or not any(
            row["launch_id"] == data["parent"] and row["stage"] == "coordinator"
            and row["status"] in ACTIVE for row in launches)):
        raise ValueError("parent must be an active coordinator")
    if len(previous) > limits["max_retries"]:
        reasons.append("retry_limit")
    elif len(previous) >= 2 and not data.get("retry_reason"):
        reasons.append("retry_justification_required")
    running = [r["stage"] for r in launches if r["status"] in ACTIVE]
    if any(s in CHECKS for s in running) or (stage in CHECKS and "worker" in running):
        reasons.append("check_active")
    if not limits["max_concurrent"] or (stage == "coordinator" and "coordinator" in running) or (
            stage != "coordinator" and sum(s != "coordinator" for s in running) >= limits["max_concurrent"]):
        reasons.append("concurrency_limit")
    return reasons


def _admit(data, launches, limits, holds, *, owners=(), owner=False):
    now = _now()
    reasons = []
    row = None
    if "launch_id" in data:
        reasons = _launch_reasons(data, launches, limits, holds)
        row = {k: v for k, v in data.items() if k not in ("limits", "holds")}
        row.setdefault("estimate", {})
        row.update(status="reserved", accepted=None, observed=None, mismatch=False, usage=None,
                   final_usage=False, aggregate=False, reserved_ms=now, updated_ms=now)
    if limits["require_coordinator"] and (row or owner) and data.get("stage") != "coordinator":
        # The host reserves the owner turn first, then admits any children.
        # A completed parent cannot cover subsequent unrecorded owner edits.
        if not any(r["stage"] == "coordinator" and r["status"] in ("reserved", "running") for r in launches):
            reasons.append("coordinator_required")
    if any(r["status"] == "unresolved" for r in launches):
        reasons.append("unresolved_launch")
    if any(r["mismatch"] for r in launches):
        reasons.append("settings_mismatch")
    if limits["hard_cap_required"] and not data.get("hard_cap_confirmed"):
        reasons.append("hard_cap_unconfirmed")
    if limits["deadline_ms"] is not None and (not data.get("critical_path_ms")
                                              or now + data["critical_path_ms"] > limits["deadline_ms"]):
        reasons.append("deadline")
    projected = _snapshot(launches + ([row] if row else []), limits, holds, now, owners=owners)
    remaining = projected["remaining_holds"]
    if data.get("stage") == "review" and "verification" in remaining:
        reasons.append("verification_outstanding")
    if (data.get("review_required") and data.get("stage") != "review"
            and remaining.get("review", {}).get("calls") != 1):
        reasons.append("review_capacity_required")
    reasons.extend(_hold_blockers(remaining, limits, launches))
    ceiling = min(limits["max_calls"], data.get("launch_limit", limits["max_calls"]))
    if projected["available"]["calls"] < limits["max_calls"] - ceiling:
        reasons.append("call_limit")
    if data.get("stage") == "review" and data.get("review_required"):
        prior = _snapshot(launches, limits, holds, now, owners=owners)["remaining_holds"]
        if prior.get("review", {}).get("calls") != 1:
            reasons.append("review_not_reserved")
    for key in COSTS:
        if limits["max_" + key] is None:
            continue
        if (row and not row["estimate"].get(key)) or any(
                h.get(key) is None or (h["calls"] and not h[key]) for h in remaining.values()):
            reasons.append(key + "_estimate_required")
        if projected["unknown"][key]:
            reasons.append(key + "_usage_unknown")
        elif projected["available"][key] < 0:
            reasons.append(key + "_limit")
    return row, reasons


def _event(row, data, operation):
    """Snapshots are cumulative per launch. Replays do not increment any counter."""
    terminal = row["status"] in FINAL
    if terminal and row["status"] != data["status"]:
        raise ValueError("cannot change terminal launch status")
    result = dict(row, status=data["status"])
    if "host_thread" in data:
        if "host_thread" in row and row["host_thread"] != data["host_thread"]:
            raise ValueError("cannot change host thread receipt")
        result["host_thread"] = data["host_thread"]
    sources = set(row.get("mismatch_sources", []))
    if data.get("mismatch"):
        sources.add("host")
    for key in ("accepted", "observed"):
        if data.get(key) is not None:
            result[key] = data[key]
            differing = [name for name, value in data[key].items()
                         if value is not None and row["requested"][name] != value]
            if differing:
                sources.update(key + "." + name for name in differing)
                result.setdefault("mismatch_evidence", data[key])
    if sources:
        result.update(mismatch=True, mismatch_sources=sorted(sources))
    usage = data.get("usage")
    old = row["usage"] or {}
    aggregate = data.get("aggregate", False)
    if aggregate and old and not row["aggregate"]:
        raise ValueError("aggregate counters cannot replace exclusive usage")
    if aggregate and usage is None:
        result["aggregate"] = True
    if "usage" in data and usage is None and not aggregate and data["status"] in ACTIVE:
        # Retain the measured floor, but no longer rely on a stale stream to
        # admit other capped work. A settings-only event can omit usage.
        result["usage_gap"] = True
    if usage is not None:
        if old and row["aggregate"] == aggregate:
            if any(old.get(k) is not None and (usage.get(k) is None or usage[k] < old[k]) for k in COUNTERS):
                raise ValueError("usage snapshot regressed")
            if old.get("reasoning_included", True) != usage.get("reasoning_included", True) and (
                    old.get("reasoning_tokens") is not None and old.get("reasoning_included", True) is not None):
                raise ValueError("reasoning counter semantics changed")
        result.pop("usage_gap", None)
        result.update(usage=usage, aggregate=aggregate, final_usage=data["status"] in FINAL)
    if result != row:
        if terminal and operation != "reconcile":
            raise ValueError("use reconcile for additional terminal evidence")
        result["updated_ms"] = _now()
        if data["status"] in FINAL:
            result.setdefault("finished_ms", result["updated_ms"])
        elif data["status"] == "running":
            result.setdefault("started_ms", result["updated_ms"])
    return result


def _finish_reasons(snapshot, request):
    reasons = []
    if snapshot["limits"]["require_coordinator"]:
        coordinators = [r for r in snapshot["launches"] if r["stage"] == "coordinator"]
        if not coordinators:
            reasons.append("coordinator_required")
        elif coordinators[-1].get("children_outstanding"):
            reasons.append("coordinator_ended_early")
    if snapshot["active"]:
        reasons.append("active_launch")
    if any(row["mismatch"] for row in snapshot["launches"]):
        reasons.append("settings_mismatch")
    for key in COSTS:
        if snapshot["limits"]["max_" + key] is not None and snapshot["unknown"][key]:
            reasons.append(key + "_usage_unknown")
    for stage, hold in snapshot["remaining_holds"].items():
        if stage != "verification" or hold["calls"] or not request.get("verification_complete"):
            reasons.append(stage + "_outstanding")
    return reasons


def _clear_owner_scope(db, saved):
    if not saved.get("closed") and saved.pop("owner_scope", None) is not None:
        saved.pop("owner_source", None)
        db.execute("UPDATE policy SET settings=? WHERE id=1", (json.dumps(saved),))


def revoke_owner_preflight(state_root, task):
    """Clear only an existing, open task's edit clearance after a refused recheck."""
    _identifier(task)
    try:
        with _database(state_root, task, False) as (db, _):
            policy = db.execute("SELECT settings FROM policy WHERE id=1").fetchone()
            if policy:
                _clear_owner_scope(db, json.loads(policy[0]))
    except _MissingLedger:
        return
    except (OSError, sqlite3.Error) as error:
        raise ValueError("could not safely revoke owner preflight") from error


def _route_reasons(row, launches, policy, route):
    """Check the revalidated plan against the same snapshot that reserves the call."""
    scope = route["scope"] if route else None
    bound_owner = policy.get("owner_scope")
    if scope is not None:
        row["route_scope"] = scope
        if route.get("source_binding"):
            row["source_binding"] = route["source_binding"]
    if row["stage"] == "worker":
        if bound_owner and bound_owner != scope:
            return ["owner_scope_conflict"]
        if (route and "planned_workers" in policy
                and policy["planned_workers"] != route["workers"]):
            # A different plan needs a new owner preflight. Reserving a
            # smaller card must never drop a pending check prerequisite.
            return ["worker_scope_conflict"]
        for active in launches:
            if active["stage"] != "worker" or active["status"] not in ACTIVE:
                continue
            # Standalone ledger clients retain their own concurrency policy.
            # A routed launch cannot be joined by presenting a copied card ID.
            if not (route or active.get("card_id") or row.get("card_id")):
                continue
            if not route or not route["parallel"] or active.get("route_scope") != scope:
                return ["worker_scope_conflict"]
    elif row["stage"] in CHECKS:
        if (not route and "planned_workers" in policy and not bound_owner
                and not policy.get("worker_only")):
            return ["owner_preflight_missing"]
        if row["stage"] == "review" and bound_owner and not route:
            return ["review_scope_required"]
        expected = route["workers"] if route else policy.get("planned_workers", [])
        if expected and (route or policy["holds"].get(row["stage"], {}).get("calls")):
            latest = {r["assignment"]: r for r in launches if r["stage"] == "worker"}
            completed = {r.get("assignment_digest") for r in latest.values() if r["status"] == "completed"
                         and not r.get("invalidated") and r.get("route_scope")}
            if not completed.issuperset(expected):
                return ["implementation_outstanding"]
    return []


def operate(state_root: Path, task: str, operation: str, request: dict, *, owner_scope=None,
            owner_thread_digest=None, _route=None) -> dict:
    """Check and persist a reservation or apply host evidence, in one transaction."""
    _identifier(task)
    admission = operation in ("init", "reserve")
    if owner_scope is not None and (not admission or not isinstance(owner_scope, str)
                                    or not re.fullmatch("[0-9a-f]{64}", owner_scope)):
        raise ValueError("invalid owner preflight")
    if owner_thread_digest is not None and (
            operation != "init" or owner_scope is None or _route is None
            or not isinstance(owner_thread_digest, str) or not re.fullmatch("[0-9a-f]{64}", owner_thread_digest)):
        raise ValueError("expected a task-scoped owner thread digest on owner preflight")
    if _route is not None:
        _fields(_route, ("scope", "parallel", "workers", "requires_owner", "active",
                         "card_id", "host_fingerprint"), ("source_binding",))
        if (not admission or type(_route["parallel"]) is not bool or type(_route["requires_owner"]) is not bool
                or not isinstance(_route["workers"], list) or len(_route["workers"]) > 2
                or any(not isinstance(d, str) or not re.fullmatch("[0-9a-f]{64}", d)
                       for d in [_route["scope"], _route["card_id"], _route["host_fingerprint"],
                                 *_route["workers"], *([_route["source_binding"]] if "source_binding" in _route else [])])):
            raise ValueError("invalid dispatch scope")
    if admission:
        _validate_reserve(request, operation == "init")
    elif operation in ("settle", "reconcile"):
        _validate_event(request, operation, task)
    elif operation == "status":
        _fields(request)
    elif operation == "finish":
        _fields(request, ("complete",), ("retain", "verification_complete"))
        if request["complete"] is not True or any(type(value) is not bool for value in request.values()):
            raise ValueError("finish requires explicit completion and boolean flags")
    else:
        raise ValueError("unsupported ledger operation")
    reasons = []
    try:
        with _database(state_root, task, admission) as (db, cleanup):
            policy = db.execute("SELECT settings FROM policy WHERE id=1").fetchone()
            saved = json.loads(policy[0]) if policy else {}
            closed = saved.get("closed", False)
            owners = saved.get("owner_threads", [])
            # Older receipts predate explicit coordinator coverage.
            prior_limits = dict(LIMITS, **saved.get("limits", {}))
            limits = dict(LIMITS, **request["limits"]) if "limits" in request else prior_limits
            existing = saved.get("holds", {})
            holds = request.get("holds", existing)
            if policy and prior_limits != limits:
                raise ValueError("task limits are fixed by the first reservation")
            adding_review = bool(policy and existing != holds)
            if adding_review and not (
                    operation == "init" and request.get("review_required") and "review" not in existing
                    and holds.get("review", {}).get("calls") == 1
                    and holds == dict(existing, review=holds["review"])):
                raise ValueError("existing holds cannot be removed or changed")
            # A refreshed card or an unbound verification call cannot widen a
            # previously admitted host ceiling. Preserve the original policy.
            ceiling = saved.get("launch_limit", limits["max_calls"])
            launches = [json.loads(record) for record, in db.execute("SELECT record FROM launches ORDER BY rowid")]
            if closed and operation not in ("status", "finish"):
                reasons.append("task_closed")
            elif admission:
                # A completed reviewer can request corrections. Invalidate its
                # approval and restore holds without resetting spend or retries.
                reopening = request.get("reopen_checks", False)
                proposed = launches
                # A covered coordinator is the host directing this correction.
                # Its own reservation stays live while the children must be idle.
                busy = any(r["status"] in ACTIVE and not (
                    limits["require_coordinator"] and r["stage"] == "coordinator"
                    and r["status"] != "unresolved") for r in launches)
                if reopening:
                    completed = any(r["stage"] in CHECKS and r["status"] == "completed"
                                    and not r.get("invalidated") for r in launches)
                    if not policy or not (holds or completed) or busy:
                        raise ValueError("reopening checks requires an idle task with holds or completed checks")
                    proposed = [dict(r, invalidated=True) if r["stage"] in CHECKS else r for r in launches]
                proposed_limit = min(ceiling, request.get("launch_limit", ceiling))
                # Keep every confirmed owner across rework and failed preflights.
                # Refusing a proposed binding must never erase existing history.
                proposed_owners = owners
                if owner_thread_digest is not None and owner_thread_digest not in owners:
                    if len(owners) >= 8:
                        raise ValueError("owner thread history is full")
                    proposed_owners = owners + [owner_thread_digest]
                binding = operation == "init" and owner_scope is not None
                row, reasons = _admit(dict(request, launch_limit=proposed_limit), proposed, limits, holds,
                                     owners=proposed_owners, owner=binding)
                coordinator = None
                if limits["require_coordinator"] and _route:
                    coordinator = next((r for r in proposed if r["stage"] == "coordinator"
                                        and r["status"] in ACTIVE), None)
                    if coordinator:
                        if coordinator["requested"] != _route["active"]:
                            reasons.append("coordinator_settings_conflict")
                        if (coordinator.get("host_fingerprint", _route["host_fingerprint"]) != _route["host_fingerprint"]
                                or (coordinator.get("card_id", _route["card_id"]) != _route["card_id"]
                                    and coordinator.get("route_scope") != _route["scope"])):
                            reasons.append("coordinator_scope_conflict")
                if row is not None:
                    reasons.extend(_route_reasons(row, proposed, saved, _route))
                if binding:
                    # A new owner edit cannot overlap workers or checks, or spend a check
                    # that was completed against an earlier version of the work.
                    if any(r["stage"] == "worker" and r["status"] in ACTIVE for r in proposed):
                        reasons.append("worker_active")
                    checks = [r for r in proposed if r["stage"] in CHECKS and not r.get("invalidated")]
                    if any(r["status"] in ACTIVE for r in checks):
                        reasons.append("check_active")
                    elif any(r["status"] == "completed" for r in checks):
                        reasons.append("reopen_checks_required")
                if operation == "reserve" and owner_scope is not None and owner_scope != saved.get("owner_scope"):
                    reasons.append("owner_preflight_missing")
                if adding_review and (busy or any(r["stage"] in CHECKS for r in launches)):
                    reasons.append("review_requires_idle_unchecked_task")
                if (not policy and request.get("stage") == "review" and request.get("review_required")
                        and "review_not_reserved" not in reasons):
                    reasons.append("review_not_reserved")
                if not reasons:
                    if coordinator and coordinator.get("route_scope") != _route["scope"]:
                        coordinator["route_scope"] = _route["scope"]
                        db.execute("UPDATE launches SET record=? WHERE id=?",
                                   (json.dumps(coordinator), coordinator["launch_id"]))
                    if reopening:
                        for check in proposed:
                            if check.get("invalidated"):
                                db.execute("UPDATE launches SET record=? WHERE id=?",
                                           (json.dumps(check), check["launch_id"]))
                        launches = proposed
                    bind_workers = bool(_route and holds and row and row["stage"] == "worker")
                    if not policy or proposed_limit < ceiling or adding_review or binding or bind_workers:
                        ceiling = proposed_limit
                        saved.update(limits=limits, holds=holds, launch_limit=ceiling)
                        if binding or adding_review:
                            saved["owner_scope"] = owner_scope
                            saved.pop("owner_source", None)
                            if binding and _route and _route.get("source_binding"):
                                saved["owner_source"] = _route["source_binding"]
                        if binding and proposed_owners:
                            owners = proposed_owners
                            saved["owner_threads"] = owners
                        if (binding or bind_workers) and _route and holds:
                            # A refused recheck revokes permission, not the
                            # prerequisites for spending an existing hold.
                            # Advice or partial delegation still leaves edits
                            # with the owner, regardless of admission order.
                            saved["worker_only"] = not _route["requires_owner"]
                            saved["planned_workers"] = _route["workers"]
                        db.execute("INSERT OR REPLACE INTO policy VALUES (1, ?)", (json.dumps(saved),))
                    if row is not None:
                        if limits["require_coordinator"] and row["stage"] == "coordinator":
                            # Approval of the previous turn cannot authorise
                            # another owner, even with identical settings.
                            _clear_owner_scope(db, saved)
                        db.execute("INSERT INTO launches VALUES (?, ?)", (row["launch_id"], json.dumps(row)))
                        launches.append(row)
                elif binding:
                    # A refused recheck invalidates any previous owner clearance.
                    _clear_owner_scope(db, saved)
            elif operation == "finish":
                if not policy:
                    raise ValueError("task has no admitted policy")
                reasons = _finish_reasons(_snapshot(launches, limits, holds, owners=owners), request)
                if not reasons:
                    closed = True
                    if request.get("verification_complete") and holds.get("verification", {}).get("calls") == 0:
                        holds.pop("verification")
                    saved.update(closed=True)
                    cleanup["remove"] = not request.get("retain", False)
                    db.execute("UPDATE policy SET settings=? WHERE id=1", (json.dumps(saved),))
            elif operation != "status":
                index = next((i for i, row in enumerate(launches) if row["launch_id"] == request["launch_id"]), None)
                if index is None:
                    raise ValueError("unknown launch")
                row = _event(launches[index], request, operation)
                if row != launches[index]:
                    if (limits["require_coordinator"] and row["stage"] == "coordinator"
                            and row["status"] in FINAL and launches[index]["status"] in ACTIVE):
                        # Persist the real transition and spend even if the parent
                        # died first. A later receipt must not rewrite the order.
                        if any(r["stage"] != "coordinator" and r["status"] in ACTIVE for r in launches):
                            row["children_outstanding"] = True
                        if row["status"] != "completed" or row.get("children_outstanding"):
                            _clear_owner_scope(db, saved)
                    db.execute("UPDATE launches SET record=? WHERE id=?", (json.dumps(row), row["launch_id"]))
                    launches[index] = row
            now = _now()
            snapshot = _snapshot(launches, limits, existing if reasons else holds, now, owners=owners)
            snapshot["available"]["calls"] -= limits["max_calls"] - ceiling
            if operation in ("status", "finish"):
                snapshot["accounting"] = _accounting(snapshot, holds, now)
            scope = "controlled_launches"
            if limits["require_coordinator"]:
                scope = ("includes_coordinator" if any(r["stage"] == "coordinator" for r in launches)
                         else "coordinator_required")
            return dict(allowed=not reasons, stop_reasons=reasons, closed=closed, launch_limit=ceiling,
                        accounting_scope=scope,
                        **({"owner_source": saved["owner_source"]} if saved.get("owner_source") else {}),
                        policy_admitted=bool(policy) or (admission and not reasons), owner_scope=saved.get("owner_scope"),
                        retained=not cleanup.get("remove"), **snapshot)
    except (OSError, sqlite3.Error) as error:
        raise ValueError("could not safely access the task ledger") from error
