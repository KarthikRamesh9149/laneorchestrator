"""Bind one host launch to a fresh v3 decision and durable local reservation."""
from __future__ import annotations

import re

from .adaptive import spawn_settings
from .ledger import COSTS, operate, revoke_owner_preflight
from .workflow import digest, revalidate

_DIFF = re.compile(r"[0-9a-f]{64}")


def _worker_brief(row, verification):
    """Project one reserved worker's scope. Keep routing and review with the owner."""
    guidance = (
        "No rerouting or delegation. Reuse context. Batch reads. Group edits and checks in sequence if safe. "
        "Preserve existing contracts. Check boundary values and failures. Return blockers on changed risk, "
        "scope or missing required checks. Include requested completion fields and evidence in the final reply."
        if row["write"] else
        "Already routed. Read only. Do not reroute or delegate. Batch scoped reads. "
        "Report evidence and gaps. Return blockers on new risks or scope changes."
    )
    brief = dict(paths=list(row["paths"]), checks=list(row["checks"]), write=row["write"],
                 independent_review_required=verification["independent_review_required"],
                 future_review=verification["future_review"], guidance=guidance)
    if "specialist" in row:
        brief["specialist"] = dict(row["specialist"])
    return brief


def checked_card(payload, task):
    if isinstance(payload, dict) and payload.get("command") == "orchestrate" and payload.get("ok") is True:
        data = payload.get("data")
        payload = data.get("route_card") if isinstance(data, dict) else None
    if (not isinstance(payload, dict) or payload.get("schema_version") != 3 or not task
            or payload.get("task") != task
            or digest({k: v for k, v in payload.items() if k != "card_id"}) != payload.get("card_id")):
        raise ValueError("expected a matching unmodified v3 card for this task")
    return payload


def _assignment_digest(card, row):
    # Time, spare slots and unrelated catalogue entries can change on a refresh.
    # The scope, required checks, intended role and actual pair must still match.
    return digest([card["task"], card["facts"], card["verification"], row])


def _owner_scope(card):
    """Bind the owner's edit permission to the assessed work across card refreshes."""
    if (not isinstance(card.get("packets"), list) or not isinstance(card.get("owner_assignments"), list)
            or not isinstance(card.get("facts"), dict) or not isinstance(card["execution"].get("active"), dict)):
        raise ValueError("incomplete owner scope, refresh the routing card")
    return digest([card["task"], card["host_fingerprint"], card["facts"], card["packets"], card["owner_assignments"],
                   card["execution"]["active"], card["verification"], card["assignments"]])


def _requires_owner(card, workers):
    """Use the same owner obligation for launch admission and final acceptance."""
    return (card["execution"].get("path") == "direct" or bool(card.get("owner_assignments"))
            or (not card["execution"]["investigation_only"] and not any(a.get("write") is True for a in workers))
            or card["verification"]["independent_review_required"])


def admit(root, task, card, assignment, request, session, models, config, *, user_preference=None):
    """Commit before exposing launch settings. Only the host may actually dispatch."""
    # A malformed or foreign card has no authority to change another task.
    card = checked_card(card, task)
    try:
        card = revalidate(card, session, models, config, user_preference=user_preference)
        if not isinstance(request, dict) or set(request) & {
            "assignment", "requested", "stage", "agent", "card_id", "host_fingerprint",
            "review_required", "assignment_digest", "launch_limit"
        }:
            raise ValueError("reservation cannot override a routing decision")
        if card["execution"]["path"] in ("blocked", "investigate"):
            raise ValueError("this route does not permit implementation or dispatch")
        needs_review = card["verification"]["independent_review_required"]
        # Only the rebuilt plan can vouch for disjoint work. Keep these
        # digests separate from the caller's reservation fields.
        scope = _owner_scope(card)
        workers = [a for a in card["assignments"] if a["stage"] == "worker"]
        route = dict(scope=scope, parallel=card["execution"]["path"] == "parallel",
                     requires_owner=_requires_owner(card, workers),
                     active=card["execution"]["active"], card_id=card["card_id"],
                     host_fingerprint=card["host_fingerprint"],
                     workers=[_assignment_digest(card, a) for a in workers])
        request = dict(request, launch_limit=session.get("launches", 0))
        provider = session.get("provider") or card["capabilities"]["provider"]
        if "source_approval" in request:
            approval = request.pop("source_approval")
            if (not isinstance(approval, str) or not _DIFF.fullmatch(approval)
                    or not session.get("session_id") or not provider or needs_review
                    or card["execution"]["investigation_only"]):
                raise ValueError("approved source requires a confirmed workspace, provider and ordinary edit")
            route["source_binding"] = digest([scope, session["session_id"], provider, approval])
        if assignment == "owner":
            if session.get("writable") is not True or card["execution"]["investigation_only"]:
                raise ValueError("owner edits require confirmed write authority")
            owner = request.get("owner_thread_digest")
            if "source_binding" in route and not owner:
                raise ValueError("approved owner input requires a task-scoped owner thread digest")
            if "owner_thread_digest" in request and (
                    not isinstance(owner, str) or not _DIFF.fullmatch(owner)):
                raise ValueError("expected a task-scoped owner thread digest")
            fields = {key: value for key, value in request.items() if key != "owner_thread_digest"}
            result = operate(root, task, "init", dict(fields, review_required=needs_review),
                             owner_scope=scope, owner_thread_digest=owner, _route=route)
            if result["allowed"] and result["limits"]["require_coordinator"]:
                if session.get("session_id") and provider:
                    result["owner_binding"] = digest([scope, session["session_id"], provider])
            return dict(result, status="owner_preflight" if result["allowed"] else "blocked", runtime_observed=False)
    except ValueError:
        if assignment == "owner":
            revoke_owner_preflight(root, task)
        raise
    row = next((a for a in card["assignments"] if a["id"] == assignment), None)
    if row is None:
        raise ValueError("assignment is not delegated on this route")
    if row["stage"] == "review":
        if not request.get("diff_id") or request.get("verification_complete") is not True:
            raise ValueError("review requires verification of the final diff and its SHA-256")

    settings = row["settings"]
    payload = dict(request, assignment=assignment, agent=row["agent"], stage=row["stage"],
                   requested=settings, card_id=card["card_id"], host_fingerprint=card["host_fingerprint"],
                   assignment_digest=_assignment_digest(card, row),
                   review_required=needs_review)
    result = operate(root, task, "reserve", payload,
                     owner_scope=scope if needs_review else None, _route=route)
    if not result["allowed"]:
        return dict(result, status="blocked", runtime_observed=False)
    selected = dict(model=settings["model"], reasoning_effort=settings["effort"], reason=row["reason"])
    launch = dict(schema_version=3, status="reserved_for_dispatch", runtime_observed=False,
                  allowed=True, launch_id=payload["launch_id"], assignment=row,
                  available=result["available"], remaining_holds=result["remaining_holds"],
                  spawn_settings=dict(spawn_settings(selected), agent_type=row["agent"]))
    if row["stage"] == "worker":
        launch["worker_brief"] = _worker_brief(row, card["verification"])
        if "source_binding" in route:
            launch["source_binding"] = route["source_binding"]
    return launch


def outcome(root, task, payload, proof):
    """Assess reported evidence. A successful launch is insufficient for acceptance."""
    card = checked_card(payload, task)
    required = {"diff_id", "checks_passed", "scope_ok", "blockers"}
    if (not isinstance(proof, dict) or required - proof.keys() or set(proof) - required - {"review"}
            or not isinstance(proof["diff_id"], str) or not _DIFF.fullmatch(proof["diff_id"])
            or any(type(proof[k]) is not bool for k in required - {"diff_id"})):
        raise ValueError("expected a final fingerprint and explicit check, scope and blocker results")
    report = operate(root, task, "status", {})
    launches = report["launches"]
    review = proof.get("review")
    if review is not None and (not isinstance(review, dict) or
                               set(review) != {"launch_id", "verdict", "diff_id", "independent"}):
        raise ValueError("invalid independent review evidence")
    assignments = card.get("assignments")
    if (not isinstance(assignments, list) or not all(isinstance(a, dict) and a.get("stage") in ("worker", "review")
            and isinstance(a.get("id"), str) for a in assignments)
            or not isinstance(card.get("execution"), dict) or not isinstance(card.get("verification"), dict)):
        raise ValueError("invalid card")
    investigate = card["execution"].get("investigation_only")
    needed = card["verification"].get("independent_review_required")
    if type(needed) is not bool or type(investigate) is not bool:
        raise ValueError("missing scope or review obligations, refresh the route card")
    needed = needed or any(r.get("review_required") for r in launches) or "review" in report["remaining_holds"]
    # The ledger groups retries of a held check even when its label changes.
    attempts = report["accounting"]["attempts"]
    latest = {row["assignment"]: row for row in launches if attempts[row["launch_id"]]["latest"]}
    workers = [a for a in assignments if a["stage"] == "worker"]

    def matches(assignment):
        record = latest.get(assignment["id"])
        return (record is not None and not record.get("invalidated")
                and record["stage"] == assignment["stage"]
                and record.get("assignment_digest") == _assignment_digest(card, assignment))

    verdict = "not_required"
    if needed:
        verdict = "missing"
        row = latest.get("review")
        # A later worker restores the review hold. Do not report an earlier
        # pass against pending, failed or changed implementation work.
        if (review and row and row["stage"] == "review" and row["status"] == "completed"
                and not row.get("review_identity_issue") and "review" not in report["remaining_holds"]
                and all(matches(a) and latest[a["id"]]["status"] == "completed" for a in workers)
                and row.get("verification_complete") and any(a["stage"] == "review" and matches(a) for a in assignments)
                and review["launch_id"] == row["launch_id"] and review["independent"] is True
                and row.get("diff_id") == proof["diff_id"] == review["diff_id"]):
            verdict = review["verdict"]
            if verdict not in ("pass", "block", "insufficient"):
                raise ValueError("unknown review verdict")
    capped = {k: report["limits"]["max_" + k] for k in COSTS if report["limits"]["max_" + k] is not None}
    capped_gap = any(report["unknown"][k] for k in capped)
    over_budget = [k for k, limit in capped.items() if report["observed"][k] > limit]
    owner_missing = _requires_owner(card, workers) and report["owner_scope"] != _owner_scope(card)
    recorded = report["accounting"]["task"]["final"]
    covered = report["limits"]["require_coordinator"]
    coordinators = [r for r in launches if r["stage"] == "coordinator"]
    coordinator_missing = covered and not coordinators
    gap = any(r.get("children_outstanding") for r in coordinators)
    needs_recovery = bool(covered and coordinators and coordinators[-1].get("children_outstanding"))
    # Numeric subtotals can be zero when nothing was measured. Only a host
    # tracking the whole workflow from its first turn can attest a total.
    workflow = dict(tokens=None, microcredits=None, elapsed_ms=None)
    coordinator_conflict = covered and any(
        r.get("card_id") == card["card_id"] and (
            r["requested"] != card["execution"]["active"]
            or r.get("host_fingerprint", card["host_fingerprint"]) != card["host_fingerprint"])
        for r in coordinators)
    pending = (owner_missing or coordinator_conflict or any(not matches(a) for a in workers)
               or (needed and verdict in ("missing", "insufficient"))
               or report["remaining_holds"].get("verification", {}).get("calls"))
    if covered and coordinators and not gap and not report["active"] and not pending:
        workflow.update(recorded, elapsed_ms=report["elapsed_ms"])
    if (not report["policy_admitted"] or owner_missing or coordinator_missing or needs_recovery or report["active"]
            or coordinator_conflict or capped_gap or over_budget
            or any(r["mismatch"] for r in launches)
            or card["execution"].get("path") == "blocked"):
        state = "blocked"
    elif proof["blockers"] or not proof["checks_passed"] or not proof["scope_ok"] or verdict == "block":
        state = "failed"
    elif any(r["status"] != "completed" for r in latest.values() if r["stage"] != "review"):
        state = "failed"
    elif (report["remaining_holds"].get("verification", {}).get("calls") or
          any(not matches(a) for a in workers)):
        state = "unfinished"
    elif needed and (verdict != "pass" or "review" in report["remaining_holds"]):
        state = "awaiting_review"
    else:
        state = "accepted"
    return dict(outcome=state, review=verdict, evidence="host_supplied", diff_id=proof["diff_id"],
                policy_admitted=report["policy_admitted"], owner_preflight_missing=owner_missing,
                over_budget=over_budget, accounting_scope=report["accounting_scope"],
                recorded_final=recorded, workflow_usage=workflow, coordinator_missing=coordinator_missing,
                coordinator_gap=gap, coordinator_recovery_required=needs_recovery,
                coordinator_conflict=coordinator_conflict,
                investigation_only=investigate,
                runtime_unconfirmed=sum(not r["observed"] or not r["observed"].get("effort") for r in launches),
                **{k: report[k] for k in ("calls", "observed", "unknown", "counter_coverage",
                                          "limits", "elapsed_ms", "available")})
