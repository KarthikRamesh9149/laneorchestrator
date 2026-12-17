"""Request-local priorities. Only a separate, direct user instruction can grant adaptation."""
from __future__ import annotations

import re

from .catalogue import resolve_family


OPERATING_MODES = ("auto", "economy", "quality", "fast")

# The work is assessed by the current coordinator, never by model-name keywords
# in a prompt, specialist description or repository. Keep these reasons visible.
START = {
    "extract": ("luna", "high", "Repeatable read with an exact source check"),
    "repeat": ("luna", "high", "Bounded one-file transformation with a deterministic check"),
    "small_ui": ("terra", "high", "Reproduced visual defect with a narrow fix"),
    "visual_check": ("terra", "low", "Single specified visual comparison"),
    "inspect_ui": ("terra", "medium", "Reproduce and compare interactions or layouts"),
    "visual": ("terra", "medium", "Routine interface work with visual evidence"),
    "mechanical": ("sol", "low", "Fully specified steps in an understood feature"),
    "code": ("sol", "medium", "Known contract and routine error paths"),
    "integration": ("sol", "high", "Multiple components and failure paths"),
    "diagnosis": ("astra", "high", "Trace interacting causes across boundaries"),
    "architecture": ("astra", "high", "Resolve competing design constraints"),
    "recovery": ("astra", "xhigh", "Ordering, rollback and partial failure interact"),
    "deep": ("astra", "max", "Indivisible problem with a funded testable hypothesis"),
    "review": ("sol", "medium", "Independent inspection of a bounded change"),
    "integration_review": ("sol", "high", "Inspect interactions and failure propagation"),
    "critical_review": ("astra", "high", "Check consequential invariants independently"),
    "recovery_review": ("astra", "xhigh", "Check interacting rollback and recovery paths"),
}

# These are hypotheses for eligible assignments, never estimates of price,
# elapsed time or quality. Keep high-consequence work and deep reasoning intact.
_CHANGES = {
    "auto": {},
    "economy": {
        "mechanical": ("luna", "high"),
        "small_ui": ("terra", "medium"),
        "code": ("terra", "medium"),
    },
    "quality": {
        "mechanical": ("sol", "medium"),
        "code": ("astra", "high"),
        "visual": ("terra", "high"),
        "inspect_ui": ("terra", "high"),
        "integration": ("astra", "high"),
        "review": ("sol", "high"),
        "integration_review": ("astra", "high"),
    },
    "fast": {
        "small_ui": ("terra", "medium"),
        "inspect_ui": ("terra", "low"),
        "visual": ("terra", "low"),
        "code": ("sol", "low"),
    },
}

_PRIORITIES = {
    "balance speed and quality": "auto",
    "save credits": "economy",
    "use fewer credits": "economy",
    "keep costs low": "economy",
    "keep this task economical": "economy",
    "minimise cost": "economy",
    "minimize cost": "economy",
    "prioritise cost": "economy",
    "prioritize cost": "economy",
    "prioritise quality": "quality",
    "prioritize quality": "quality",
    "prioritise correctness": "quality",
    "prioritize correctness": "quality",
    "quality first": "quality",
    "prioritise speed": "fast",
    "prioritize speed": "fast",
    "finish this quickly": "fast",
    "speed first": "fast",
}
_MODE = re.compile(r"(?:(?:use|prefer) (?:the )?)?(auto|economy|quality|fast)(?: mode)?")
_FIELDS = r"(model(?: and (?:thinking|reasoning)(?: level| effort)?)?|(?:thinking|reasoning)(?: level| effort)?)"
_LOCK = re.compile(r"(?:use|keep|stick with) (?:my |the )?(?:current|selected) " + _FIELDS)
_ALLOW = re.compile(r"let laneorchestrator choose (?:the )?(?:best )?" + _FIELDS)
_ONLY = re.compile(r"let laneorchestrator choose only (?:the )?(model|(?:thinking|reasoning)(?: level| effort)?)")


def resolve_preference(mode=None, user_preference=None):
    """Resolve one explicit priority or permission statement without reading task text.

    Match a complete, bounded clause. Refuse ambiguous input, quoted text and
    unsupported instructions. A mode by itself never unlocks either setting.
    """
    if mode is not None and (not isinstance(mode, str) or mode not in OPERATING_MODES):
        raise ValueError("expected auto, economy, quality or fast")
    result = dict(mode=mode or "auto", adapt_model=None, adapt_effort=None)
    if user_preference is None:
        return result
    if (not isinstance(user_preference, str) or not 1 <= len(user_preference) <= 160
            or not user_preference.isascii() or not user_preference.isprintable()):
        raise ValueError("expected one short, direct user preference")
    clause = " ".join(user_preference.lower().split()).removeprefix("please ")
    if clause.endswith((".", "!")):
        clause = clause[:-1]
    choice = _MODE.fullmatch(clause)
    priority = choice[1] if choice else _PRIORITIES.get(clause)
    if priority:
        if mode and priority != mode:
            raise ValueError("conflicting operating modes")
        result["mode"] = priority
        return result
    only = _ONLY.fullmatch(clause)
    if only:
        result.update(adapt_model=only[1] == "model", adapt_effort=only[1] != "model")
        return result
    lock = _LOCK.fullmatch(clause)
    fields = lock or _ALLOW.fullmatch(clause)
    if not fields:
        raise ValueError("ambiguous preference, supply one mode or a direct setting instruction")
    if "model" in fields[1]:
        result["adapt_model"] = lock is None
    if fields[1] != "model":
        result["adapt_effort"] = lock is None
    return result


def resolve_mode(mode=None, user_preference=None):
    return resolve_preference(mode, user_preference)["mode"]


def request_session(session, mode=None, user_preference=None):
    """Constrain a copy. Explicit denials from either side always win."""
    declared = session.get("operating_mode")
    if "operating_mode" in session and declared not in OPERATING_MODES:
        raise ValueError("invalid session operating mode")
    if declared is not None and mode is not None and declared != mode:
        raise ValueError("conflicting operating modes")
    choice = resolve_preference(mode if mode is not None else declared, user_preference)
    current = dict(session, operating_mode=choice["mode"])
    for field in ("adapt_model", "adapt_effort"):
        if choice[field] is not None:
            current[field] = choice[field] and session.get(field, True)
    return current


def starting_point(work, mode="auto"):
    """Prefer a work-specific pair only on fields the host allows us to change."""
    if not isinstance(work, str) or work not in START:
        raise ValueError("unknown assignment type")
    if mode not in OPERATING_MODES:
        raise ValueError("invalid operating mode")
    family, effort, reason = START[work]
    family, effort = _CHANGES[mode].get(work, (family, effort))
    return family, effort, reason


def starting_points(models, mode="auto"):
    """Describe policy defaults without claiming authority to use a pair."""
    result = {}
    for work in START:
        family, effort, reason = starting_point(work, mode)
        result[work] = dict(model=resolve_family(models, family, effort), effort=effort, reason=reason)
    return result
