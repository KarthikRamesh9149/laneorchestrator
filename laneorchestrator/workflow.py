"""Deterministic v3 routing over host-inspected facts. No calls or file mutations."""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
import re
import time
import unicodedata

from .assignments import (EXECUTOR, READS, REVIEWS, REVIEWER, SMALL, SMALL_EXECUTOR,
                          START, host_role_intents, recommendation, role_intents, specialist_advice)
from .catalogue import MODES, bind_capabilities
from .models import is_valid_model_id, is_valid_reasoning_effort
from .operating import request_session
from .routing import (RouteFacts, _adaptive_text, capacity_question, normalize, validate_route_facts,
                      worker_prohibited, workflow_editorial_target, workflow_risk_signals, workflow_scope_uncertain)

SESSION_FLAGS = ("writable", "independent", "isolated_writes", "fresh_review", "require_isolation",
                 "read_only_enforced", "adapt_model", "adapt_effort", "long_running", "parallel_mode")
SESSION_KEYS = {"task", "session_id", "provider", "client", "active", "profiles", "launches",
                "depth", "reviewer", "review_override", "image_models", "review_work",
                "operating_mode", "role_intents", *SESSION_FLAGS}
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}")
_VISUAL = {"small_ui", "visual_check", "inspect_ui", "visual"}
# Only the host can attest that a handoff is optional. Keep the original
# proposal when the objective itself suggests a request for another agent.
_HANDOFF = re.compile(
    r"\b(?:delegat\w*|dispatch|spawn|outsource|hand ?off|hand (?:it|this) off|"
    r"laneorchestrator (?:terra|luna) executor|"
    r"(?:use|using|ask|have|let|assign|send|pass|give|route|involve|engage|launch|run|call|"
    r"request|require|want|need|with|via|by|another|separate|different) (?:\w+ ){0,5}"
    r"(?:workers?|(?:sub ?)?agents?|specialists?|executors?|developers?|someone else))\b")


def _handoff_intent(objective, owner_ready):
    """Formatting can hide either a request or a prohibition. Vetoes win."""
    if worker_prohibited(objective):
        return "forbidden"
    if not owner_ready:
        return None
    visible = _adaptive_text(objective)
    # Preserve clause boundaries for the no-launch check. Map formatted role
    # names to a noun it recognises before looking for positive requests.
    plain = re.sub(r"[`*_~\[\]]", "", visible)
    plain = re.sub(r"\b(?:sub\W+agents?|(?:laneorchestrator\W+(?:terra|luna)\W+|default )?executors?)\b",
                   "worker", plain)
    plain = re.sub(r"\b(?:ask|tell|instruct)\b", "use", plain)
    if plain != visible and worker_prohibited(plain):
        return "investigate" if workflow_scope_uncertain(plain) else "forbidden"
    if any(_HANDOFF.search(normalize(clause)) for clause in re.split(r"[.!?;]", visible)):
        return "requested"
    return None


def digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _identifier(value):
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError("invalid task, session or assignment identifier")


def _session(session):
    if not isinstance(session, dict) or set(session) - SESSION_KEYS:
        raise ValueError("unknown host session fields")
    for key in ("task", "session_id", "provider", "client"):
        if key in session:
            _identifier(session[key])
    if "reviewer" in session and not is_valid_model_id(session["reviewer"]):
        raise ValueError("invalid reviewer identifier")
    if any(type(session.get(key, False)) is not bool for key in SESSION_FLAGS):
        raise ValueError("host flags must be boolean")
    for key in ("launches", "depth"):
        value = session.get(key, 0)
        if type(value) is not int or not 0 <= value <= 1000:
            raise ValueError("invalid capacity or depth")
    active = session.get("active")
    if active is not None and (not isinstance(active, dict) or set(active) != {"model", "effort"}
                               or not is_valid_model_id(active["model"])
                               or not is_valid_reasoning_effort(active["effort"])):
        raise ValueError("invalid active pair")
    profiles = session.get("profiles", {})
    if (not isinstance(profiles, dict) or len(profiles) > 256
            or any(not is_valid_model_id(k) or v not in ("neutral", "pinned", "unknown")
                   for k, v in profiles.items())):
        raise ValueError("invalid loaded profiles")
    images = session.get("image_models", [])
    if not isinstance(images, list) or len(images) > 128 or not all(map(is_valid_model_id, images)):
        raise ValueError("invalid image capabilities")
    return host_role_intents(session)


def _text(value, limit=500):
    if (not isinstance(value, str) or not value.strip() or len(value) > limit
            or any(not c.isprintable() for c in value)):
        raise ValueError("expected a bounded plain-text reason or check")


def _packet(packet, extra):
    fields = {"id", "work", "reason", "checks"}
    optional = {"paths", "agent", "specialist", "override", "funded_hypothesis", "owner_ready"}
    if not isinstance(packet, dict) or fields - packet.keys() or set(packet) - fields - optional:
        raise ValueError("invalid assignment shape")
    _identifier(packet["id"])
    if type(packet.get("owner_ready", False)) is not bool:
        raise ValueError("owner_ready must be boolean")
    work = packet["work"]
    if (not isinstance(work, str) or work not in START or work in REVIEWS or packet["id"] in ("owner", "review")
            or not isinstance(packet.get("agent", ""), str)):
        raise ValueError("invalid worker type, role or reserved review id")
    _text(packet["reason"])
    if not isinstance(packet["checks"], list) or not 1 <= len(packet["checks"]) <= 12:
        raise ValueError("an assignment needs 1 to 12 acceptance checks")
    for check in packet["checks"]:
        _text(check)
    if work == "deep" and packet.get("funded_hypothesis") is not True:
        raise ValueError("max requires a funded testable hypothesis")
    paths = packet.get("paths", [])
    if not isinstance(paths, list) or len(paths) > 64 or (work in READS and paths):
        raise ValueError("invalid writable scope")
    for path in paths:
        _text(path)
        if (any(c in path for c in "\\:*?[]") or
                any(p.casefold() in ("", ".", "..", ".git") for p in path.split("/"))):
            raise ValueError("ownership requires exact repository-relative paths")
    if work in SMALL and len(paths) != 1:
        raise ValueError("small edits require one owned file")
    if "agent" in packet and packet["agent"] not in role_intents() and packet["agent"] not in extra:
        raise ValueError("unknown bundled role or missing host evidence for a custom role")
    if "specialist" in packet:
        if packet.get("agent") not in extra:
            raise ValueError("specialist advice requires an explicit neutral host role")
        return specialist_advice(packet["specialist"], write=bool(paths))


def _disjoint(packets):
    seen = []
    for packet in packets:
        for path in packet.get("paths", []):
            key = unicodedata.normalize("NFC", path.casefold()) + "/"
            if any(key.startswith(p) or p.startswith(key) for p in seen):
                return False
            seen.append(key)
    return True


def _native_advice(session, models, config):
    if not session.get("adapt_effort") or config.preset in ("manual", "selected"):
        return None
    active = session.get("active") or {}
    if active.get("effort") in MODES or session.get("depth"):
        return None
    model = active.get("model")
    mode = "persistent" if session.get("long_running") else "ultra" if (
        session.get("parallel_mode") and session.get("independent")) else None
    if mode and mode in models.get(model, ()):
        return dict(model=model, mode=mode, activated=False, requires_opt_in=True,
                    requirements=["checkpoints", "deadline", "stop condition", "budget"]
                    if mode == "persistent" else ["independent scopes", "one scheduler", "budget"])
    return None


def _propose(work, agent, session, models, config, write, override):
    if not write and session.get("require_isolation") and not session.get("read_only_enforced"):
        raise ValueError("required read-only isolation unconfirmed")
    if session.get("profiles", {}).get(agent) != "neutral":
        raise ValueError("loaded role is absent, pinned or unverified")
    result = recommendation(work, agent, session, models, config, write=write, override=override)
    if work in _VISUAL and result["settings"]["model"] not in session.get("image_models", ()):
        raise ValueError("image capability is unconfirmed")
    return result


def _review(session, models, config, critical, recovery):
    if not session.get("fresh_review"):
        raise ValueError("fresh review unavailable")
    default = "recovery_review" if recovery else "critical_review" if critical else "review"
    work = session.get("review_work", default)
    if not isinstance(work, str) or work not in REVIEWS or (
            critical and work not in ("critical_review", "recovery_review")) or (
            recovery and work != "recovery_review"):
        raise ValueError("invalid review depth for this risk")
    row = _propose(work, session.get("reviewer", REVIEWER), session, models, config,
                   False, session.get("review_override"))
    return dict(row, id="review", stage="review", paths=[], fresh=True,
                checks=["original criteria", "verified final diff", "unresolved blockers"])


def _worker(packet, session, models, config, critical, advice):
    work = packet["work"]
    write = bool(packet.get("paths"))
    if critical and write and work not in ("architecture", "recovery", "deep", "integration"):
        raise ValueError("consequential change needs reassessment by the owner")
    agent = packet.get("agent", SMALL_EXECUTOR if work in SMALL else EXECUTOR)
    if agent == SMALL_EXECUTOR and work not in SMALL:
        raise ValueError("small task executor requires bounded low-risk work")
    row = _propose(work, agent, session, models, config, write, packet.get("override"))
    if advice is not None:
        row["specialist"] = advice
    return dict(row, id=packet["id"], stage="worker", paths=packet.get("paths", []),
                checks=packet["checks"], benefit=packet["reason"])


def plan(facts, session, models, packets, config, *, now=None, mode=None, user_preference=None):
    """Compile a short-lived private decision from trusted coordinator evidence."""
    validate_route_facts(facts)
    extra = _session(session)
    session = request_session(session, mode, user_preference)
    mode = session["operating_mode"]
    session, models, capabilities = bind_capabilities(session, models)
    if not isinstance(packets, list) or len(packets) > 2:
        raise ValueError("propose at most two assignments per wave")
    advice_by_packet = [_packet(packet, extra) for packet in packets]
    if len(set(p["id"] for p in packets)) != len(packets):
        raise ValueError("duplicate assignment id")
    feasibility = capacity_question(facts.objective)
    handoff = _handoff_intent(facts.objective, any(p.get("owner_ready") for p in packets))
    uncertain = workflow_scope_uncertain(facts.objective) or handoff == "investigate"
    investigate = (facts.read_only or facts.risk == "unknown" or not facts.known_area
                   or not facts.acceptance_criteria or uncertain or feasibility)
    bounded = (not investigate and not packets and facts.files == 1
               and not facts.require_review and facts.risk in ("normal", "low"))
    signals = workflow_risk_signals(facts.objective, bounded=bounded)
    recovery = any(p["work"] == "recovery" for p in packets)
    editorial = (not investigate and not recovery and facts.change_scope == "editorial"
                 and facts.risk == "low" and workflow_editorial_target(facts.objective))
    critical = facts.risk == "high" or (bool(signals) and not editorial) or recovery
    review = critical or facts.require_review
    checks = (["evidence", "no edits"] if investigate else ["diff"] if editorial else
              ["scope", "representative case", "failure case"])
    if feasibility:
        checks.extend(["dependencies and holds", "confirm capacity before launch"])
    if bounded and not signals and "audit" in facts.objective.casefold().split():
        checks.append("unchanged audit history")
    if (len(packets) > 1 or facts.files > 1) and not investigate and not editorial:
        checks.append("integration")
    if critical and not investigate:
        checks.extend(["invariants", "recovery"])
    if mode == "quality" and not investigate and not editorial:
        checks.append("regression coverage")
    capacity = min(8, session.get("launches", 0))
    active = session.get("active") or {}
    if (session.get("depth") or active.get("effort") in MODES or not models
            or not all(session.get(k) for k in ("task", "session_id", "active"))):
        capacity = 0
    notes, workers, owners = [], [], []
    if feasibility:
        notes.append("Assess only. Do not reserve or launch workers")
    elif handoff in ("forbidden", "investigate") or (uncertain and not facts.read_only):
        # A diagnostic packet alone cannot resolve a conflicting edit request.
        capacity = 0
        notes.append("Keep this task with the owner. No worker launches")
    elif uncertain:
        notes.append("Clarify the target or conflicting scope before editing")
    reviewer = None
    path = "investigate" if investigate else "direct"
    if not investigate and session.get("writable") is not True:
        path = "blocked" if session.get("writable") is False else "direct"
        notes.append("Confirm write authority before editing")
        capacity = 0
    if review and not investigate and path != "blocked":
        try:
            if not capacity:
                raise ValueError("independent review capacity unavailable")
            reviewer = _review(session, models, config, critical, recovery)
            capacity -= 1
        except ValueError as error:
            path = "blocked"
            notes.append(str(error))
    if (investigate and not feasibility and len(packets) == 1 and packets[0]["work"] in READS
            and not packets[0].get("paths") and capacity):
        try:
            workers.append(_worker(packets[0], session, models, config, critical, advice_by_packet[0]))
            path = "delegate"
        except ValueError as error:
            if packets[0].get("override") is not None:
                raise
            notes.append(str(error))
    if path == "investigate" and any(p.get("override") is not None for p in packets):
        raise ValueError("explicit assignment unavailable for this read-only investigation")
    if path == "direct" and len(packets) > 1 and (
            not session.get("independent") or not _disjoint(packets)
            or any(p.get("paths") for p in packets) and not session.get("isolated_writes")):
        notes.append("Sequence shared or unisolated work with the owner")
        capacity = 0
    if path == "direct":
        # Preserve input and advice together. Optional work cannot consume
        # capacity needed for a user's explicit assignment later in the list.
        pairs = zip(packets, advice_by_packet)
        for packet, guidance in sorted(pairs, key=lambda pair: pair[0].get("override") is None):
            optional = packet.get("override") is None
            try:
                if editorial and facts.files == 1 and optional:
                    raise ValueError("Keep the single wording change with the owner")
                if mode == "economy" and optional and workers:
                    raise ValueError("Economy keeps a second optional assignment with the owner")
                if not capacity:
                    raise ValueError("No spare launch or confirmed dispatch capabilities")
                worker = _worker(packet, session, models, config, critical, guidance)
                if (mode == "economy" and optional and packet.get("owner_ready") and not review
                        and len(packets) == 1 and facts.files == 1 and len(worker["paths"]) == 1
                        and worker["work"] in ("code", "mechanical", "repeat", "small_ui")
                        and "agent" not in packet and worker["settings"] == active and handoff is None):
                    owners.append(packet["id"])
                    notes.append("Economy keeps this edit with the owner who has the context and matching settings")
                    continue
                workers.append(worker)
                capacity -= 1
            except ValueError as error:
                if packet.get("override") is not None:
                    raise ValueError("explicit assignment unavailable: " + str(error)) from error
                if str(error) not in notes:
                    notes.append(str(error))
                owners.append(packet["id"])
        # Preserve validated acceptance criteria for every retained packet,
        # including capacity fallbacks. These are data, never dispatch authority.
        for packet in packets:
            if packet["id"] in owners:
                checks.extend(check for check in packet["checks"] if check not in checks)
        path = ("parallel" if len(workers) == 2 else "delegate" if workers else "direct")
    if workers and not investigate and not any(w["write"] for w in workers) and not owners:
        # Read-only advice cannot deliver an implementation. Keep a distinct
        # owner obligation even when all proposed assignments were delegated.
        owners.append("owner")
        notes.append("Preflight the owner for implementation after read-only advice")
    if workers:
        notes.extend(w["benefit"] for w in workers)
    if not notes and not workers:
        notes.append("Inspect scope without edits" if investigate else "Current owner has sufficient context")
    advice = _native_advice(session, models, config) if not workers and not reviewer and path == "direct" else None
    stamped = int(time.time()) if now is None else now
    fingerprint = digest([session, models, capabilities, config.preset, {k: asdict(v) for k, v in config.roles.items()}])
    card = dict(schema_version=3, created_at=stamped, expires_at=stamped + 300,
                facts=asdict(facts), packets=packets, task=session.get("task"),
                host_fingerprint=fingerprint, risk_signals=signals, operating_mode=mode,
                capabilities=capabilities,
                locks={k: not session.get("adapt_" + k) or config.preset == "selected"
                       for k in ("model", "effort")},
                execution=dict(path=path, active=active, status="not_dispatched",
                               investigation_only=investigate,
                               reserve_before_edit=bool(reviewer), reasons=notes, runtime_observed=False),
                owner_assignments=owners, assignments=workers + ([reviewer] if reviewer else []),
                verification=dict(checks=checks, independent_review_required=review and not investigate,
                                  future_review=review and investigate),
                mode_advice=advice)
    return dict(card, card_id=digest(card))


def owner_summary(facts, config, *, mode=None, user_preference=None):
    """Project a v3 decision without supplying any dispatch or write authority."""
    card = plan(facts, {}, {}, [], config, mode=mode, user_preference=user_preference)
    execution = card["execution"]
    summary = dict(schema_version=card["schema_version"], path=execution["path"],
                   reasons=execution["reasons"], **card["verification"])
    if mode is not None or user_preference is not None:
        summary["operating_mode"] = card["operating_mode"]
    return summary


def revalidate(card, session, models, config, *, now=None, user_preference=None):
    """Rebuild against current capabilities. Digests detect drift, not provenance."""
    now = int(time.time()) if now is None else now
    if (not isinstance(card, dict) or card.get("schema_version") != 3 or
            type(card.get("created_at")) is not int or not 0 <= now - card["created_at"] < 300):
        raise ValueError("missing, expired or future routing card")
    if not isinstance(card.get("facts"), dict) or set(card["facts"]) != set(RouteFacts.__dataclass_fields__):
        raise ValueError("invalid original facts")
    expected = plan(RouteFacts(**card["facts"]), session, models, card.get("packets"),
                    config, now=card["created_at"], mode=card.get("operating_mode"),
                    user_preference=user_preference)
    if digest(expected) != digest(card):
        raise ValueError("card, settings or host changed, reassess before dispatch")
    return expected
