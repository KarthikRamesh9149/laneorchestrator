"""Deterministic v3 routing over host-inspected facts. No calls or file mutations."""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
import re
import time
import unicodedata

from .assignments import (EXECUTOR, READS, REVIEWS, REVIEWER, SMALL, SMALL_EXECUTOR,
                          START, recommendation, role_intents)
from .catalogue import MODES, validate_host_models
from .models import is_valid_model_id, is_valid_reasoning_effort
from .routing import (RouteFacts, contains_term, has_editorial_target, normalize,
                      validate_route_facts, workflow_risk_signals)

SESSION_FLAGS = ("writable", "independent", "isolated_writes", "fresh_review", "require_isolation",
                 "read_only_enforced", "adapt_model", "adapt_effort", "long_running", "parallel_mode")
SESSION_KEYS = {"task", "session_id", "provider", "client", "active", "profiles", "launches",
                "depth", "reviewer", "review_override", "image_models", "review_work", *SESSION_FLAGS}
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}")
_VISUAL = {"small_ui", "visual_check", "inspect_ui", "visual"}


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


def _text(value, limit=500):
    if (not isinstance(value, str) or not value.strip() or len(value) > limit
            or any(not c.isprintable() for c in value)):
        raise ValueError("expected a bounded plain-text reason or check")


def _packet(packet):
    fields = {"id", "work", "reason", "checks"}
    optional = {"paths", "agent", "override", "funded_hypothesis"}
    if not isinstance(packet, dict) or fields - packet.keys() or set(packet) - fields - optional:
        raise ValueError("invalid assignment shape")
    _identifier(packet["id"])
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
    if "agent" in packet and packet["agent"] not in role_intents():
        raise ValueError("unknown bundled role")


def _disjoint(packets):
    seen = []
    for packet in packets:
        for path in packet.get("paths", []):
            key = unicodedata.normalize("NFC", path.casefold()) + "/"
            if any(key.startswith(p) or p.startswith(key) for p in seen):
                return False
            seen.append(key)
    return True


def _mode(session, models, config):
    if not session.get("adapt_effort") or config.preset in ("manual", "selected"):
        return None
    active = session.get("active", {})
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


def _review(session, models, config, critical):
    if not session.get("fresh_review"):
        raise ValueError("fresh review unavailable")
    work = session.get("review_work", "critical_review" if critical else "review")
    if not isinstance(work, str) or work not in REVIEWS or (
            critical and work not in ("critical_review", "recovery_review")):
        raise ValueError("invalid review depth for this risk")
    row = _propose(work, session.get("reviewer", REVIEWER), session, models, config,
                   False, session.get("review_override"))
    return dict(row, id="review", stage="review", paths=[], fresh=True,
                checks=["original criteria", "verified final diff", "unresolved blockers"])


def _worker(packet, session, models, config, critical):
    work = packet["work"]
    write = bool(packet.get("paths"))
    if critical and write and work not in ("architecture", "recovery", "deep", "integration"):
        raise ValueError("consequential change needs reassessment by the owner")
    agent = packet.get("agent", SMALL_EXECUTOR if work in SMALL else EXECUTOR)
    if agent == SMALL_EXECUTOR and work not in SMALL:
        raise ValueError("small task executor requires bounded low-risk work")
    row = _propose(work, agent, session, models, config, write, packet.get("override"))
    return dict(row, id=packet["id"], stage="worker", paths=packet.get("paths", []),
                checks=packet["checks"], benefit=packet["reason"])


def plan(facts, session, models, packets, config, *, now=None):
    """Compile a short-lived private decision from trusted coordinator evidence."""
    validate_route_facts(facts)
    _session(session)
    models = validate_host_models(models) if models else {}
    if not isinstance(packets, list) or len(packets) > 2:
        raise ValueError("propose at most two assignments per wave")
    for packet in packets:
        _packet(packet)
    if len(set(p["id"] for p in packets)) != len(packets):
        raise ValueError("duplicate assignment id")
    signals = workflow_risk_signals(facts.objective)
    normalized = normalize(unicodedata.normalize("NFKC", facts.objective))
    signals.extend(t for t in ("access rules", "access rule", "privacy controls", "privacy settings",
                               "account balance", "account balances", "personal information")
                   if contains_term(normalized, t))
    investigate = facts.read_only or facts.risk == "unknown" or not facts.known_area or not facts.acceptance_criteria
    editorial = (not investigate and facts.change_scope == "editorial" and facts.risk == "low"
                 and has_editorial_target(facts.objective))
    critical = (facts.risk == "high" or (bool(signals) and not editorial)
                or any(p["work"] == "recovery" for p in packets))
    review = critical or facts.require_review
    checks = (["evidence", "no edits"] if investigate else ["diff"] if editorial else
              ["scope", "representative case", "failure case"])
    if (len(packets) > 1 or facts.files > 1) and not investigate and not editorial:
        checks.append("integration")
    if critical and not investigate:
        checks.extend(["invariants", "recovery"])
    capacity = min(8, session.get("launches", 0))
    active = session.get("active") or {}
    if (session.get("depth") or active.get("effort") in MODES or not models
            or not all(session.get(k) for k in ("task", "session_id", "active"))):
        capacity = 0
    notes, workers, owners = [], [], []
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
            reviewer = _review(session, models, config, critical)
            capacity -= 1
        except ValueError as error:
            path = "blocked"
            notes.append(str(error))
    if (investigate and len(packets) == 1 and packets[0]["work"] in READS
            and not packets[0].get("paths") and capacity):
        try:
            workers.append(_worker(packets[0], session, models, config, critical))
            path = "delegate"
        except ValueError as error:
            if packets[0].get("override") is not None:
                raise
            notes.append(str(error))
    if path == "direct" and len(packets) > 1 and (
            not session.get("independent") or not _disjoint(packets)
            or any(p.get("paths") for p in packets) and not session.get("isolated_writes")):
        notes.append("Sequence shared or unisolated work with the owner")
        capacity = 0
    if path == "direct":
        for packet in packets:
            try:
                if not capacity:
                    raise ValueError("No spare launch or confirmed dispatch capabilities")
                workers.append(_worker(packet, session, models, config, critical))
                capacity -= 1
            except ValueError as error:
                if packet.get("override") is not None:
                    raise ValueError("explicit assignment unavailable: " + str(error)) from error
                notes.append(str(error))
                owners.append(packet["id"])
        path = ("parallel" if len(workers) == 2 else "delegate" if workers else "direct")
    if workers:
        notes.extend(w["benefit"] for w in workers)
    if not notes and not workers:
        notes.append("Inspect scope without edits" if investigate else "Current owner has sufficient context")
    mode = _mode(session, models, config) if not workers and path == "direct" else None
    stamped = int(time.time()) if now is None else now
    fingerprint = digest([session, models, config.preset, {k: asdict(v) for k, v in config.roles.items()}])
    card = dict(schema_version=3, created_at=stamped, expires_at=stamped + 300,
                facts=asdict(facts), packets=packets, task=session.get("task"),
                host_fingerprint=fingerprint, risk_signals=signals,
                locks={k: not session.get("adapt_" + k) or config.preset == "selected"
                       for k in ("model", "effort")},
                execution=dict(path=path, active=active, status="not_dispatched",
                               investigation_only=investigate,
                               reserve_before_edit=bool(reviewer), reasons=notes, runtime_observed=False),
                owner_assignments=owners, assignments=workers + ([reviewer] if reviewer else []),
                verification=dict(checks=checks, independent_review_required=review and not investigate,
                                  future_review=review and investigate),
                mode_advice=mode)
    return dict(card, card_id=digest(card))


def owner_summary(facts, config):
    """Project a v3 decision without supplying any dispatch or write authority."""
    card = plan(facts, {}, {}, [], config)
    execution = card["execution"]
    return dict(schema_version=card["schema_version"], path=execution["path"],
                reasons=execution["reasons"], **card["verification"])


def revalidate(card, session, models, config, *, now=None):
    """Rebuild against current capabilities. Digests detect drift, not provenance."""
    now = int(time.time()) if now is None else now
    if (not isinstance(card, dict) or card.get("schema_version") != 3 or
            type(card.get("created_at")) is not int or not 0 <= now - card["created_at"] < 300):
        raise ValueError("missing, expired or future routing card")
    if not isinstance(card.get("facts"), dict) or set(card["facts"]) != set(RouteFacts.__dataclass_fields__):
        raise ValueError("invalid original facts")
    expected = plan(RouteFacts(**card["facts"]), session, models, card.get("packets"),
                    config, now=card["created_at"])
    if digest(expected) != digest(card):
        raise ValueError("card, settings or host changed, reassess before dispatch")
    return expected
