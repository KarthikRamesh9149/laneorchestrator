"""Per-assignment choices shared by core profiles and bundled specialists."""
from __future__ import annotations

from functools import lru_cache
import re
from types import MappingProxyType

from .catalogue import LEVELS, PREFERENCES, PRESETS, family_of, resolve_family, validate_host_models
from .models import is_valid_model_id
from .operating import START, starting_point
from .profiles import render_profiles
from .voltagent import PACK_PREFIX, render_pack

REVIEWS = frozenset(("review", "integration_review", "critical_review", "recovery_review"))
SMALL = frozenset(("repeat", "small_ui"))
READS = REVIEWS | {"extract", "visual_check", "inspect_ui", "diagnosis"}
REVIEWER = "laneorchestrator-sol-reviewer"
EXECUTOR = "laneorchestrator-terra-executor"
SMALL_EXECUTOR = "laneorchestrator-luna-executor"


@lru_cache(maxsize=1)
def role_intents():
    """Only pinned bundled sources supply profile intent. The host grants access."""
    from .config import DEFAULT_ROLES
    from .models import EffectiveConfig

    profiles = render_profiles(EffectiveConfig(2, DEFAULT_ROLES, "defaults"))
    result = {}
    for name, blob in {**profiles, **render_pack()}.items():
        header = blob.split(b"developer_instructions", 1)[0]
        intents = re.findall(rb'^sandbox_mode = "(read-only|workspace-write)"$', header, re.M)
        if len(intents) != 1 or re.search(rb"^model(?:_reasoning_effort)?\s*=", header, re.M):
            raise ValueError("expected a model-neutral role with explicit permission intent")
        result[name[:-5]] = intents[0].decode("ascii")
    return MappingProxyType(result)


def host_role_intents(session):
    """Accept additional roles only from the host's current neutral bindings."""
    extra = session.get("role_intents", {})
    profiles = session.get("profiles", {})
    if not isinstance(extra, dict) or not isinstance(profiles, dict) or len(extra) > 256:
        raise ValueError("invalid host role intents")
    for name, intent in extra.items():
        # The ledger stores agent IDs as opaque identifiers up to 80 characters.
        if (not is_valid_model_id(name) or len(name) > 80 or name in role_intents()
                or profiles.get(name) != "neutral" or intent not in ("read-only", "workspace-write")):
            raise ValueError("expected a neutral non-bundled host role with explicit permission intent")
    return extra


def specialist_advice(name, *, write):
    """Project one description from the verified pack, never the profile body."""
    if not isinstance(name, str) or not name.startswith(PACK_PREFIX) or name not in role_intents():
        raise ValueError("unknown bundled specialist")
    if write and role_intents()[name] == "read-only":
        raise ValueError("read-only specialist cannot advise a write assignment")
    # Recheck the pinned source at reservation, even in a long-lived process.
    header = render_pack()[name + ".toml"].split(b"developer_instructions", 1)[0].decode("utf-8")
    descriptions = re.findall(r'^description = "([^"\\\n]{1,320})"$', header, re.M)
    if len(descriptions) != 1 or not descriptions[0].isprintable():
        raise ValueError("invalid bundled specialist description")
    return dict(name=name, description=descriptions[0])


def _role_for(work):
    if work in REVIEWS:
        return "independent_reviewer"
    return "small_task_executor" if work in SMALL else "main_implementer"


def _selection(work, session, models, config, override):
    """Resolve locks independently. An override is an explicit user selection."""
    mode = session.get("operating_mode", "auto")
    family, effort, reason = starting_point(work, mode)
    models = validate_host_models(models)
    if config.preset not in PRESETS:
        raise ValueError("unknown model preset")
    active = session.get("active")
    if (not isinstance(active, dict) or set(active) != {"model", "effort"}
            or not is_valid_model_id(active["model"]) or active["effort"] not in LEVELS):
        raise ValueError("worker selection requires an active single-agent pair")
    if override is None:
        override = {}
    elif not isinstance(override, dict) or not override or set(override) - {"model", "effort"}:
        raise ValueError("invalid explicit selection")
    if config.preset == "all-astra":
        family = "astra"
    allowed = {}
    for field in ("model", "effort"):
        adapt = session.get("adapt_" + field, False)
        if type(adapt) is not bool:
            raise ValueError("adaptation permissions must be boolean")
        allowed[field] = adapt and config.preset != "selected"
        if not allowed[field] and field in override and override[field] != active[field]:
            raise ValueError("explicit selection conflicts with active lock")
    manual = config.roles[_role_for(work)] if config.preset == "manual" else None
    if "effort" in override:
        effort = override["effort"]
        effort_source = "explicit"
    elif not allowed["effort"]:
        effort = active["effort"]
        effort_source = "inherited"
    elif manual:
        effort = manual.reasoning_effort
        effort_source = "manual"
    else:
        effort_source = mode
    if effort not in LEVELS:
        raise ValueError("worker requires an ordinary reasoning effort")
    if "model" in override:
        model = override["model"]
        model_source = "explicit"
    elif not allowed["model"]:
        model = active["model"]
        model_source = "inherited"
    elif manual:
        model = manual.model
        model_source = "manual"
    elif family_of(active["model"]) == family and effort in models.get(active["model"], ()):
        model = active["model"]
        model_source = "active_family"
    else:
        model = resolve_family(models, family, effort)
        model_source = "all-astra" if config.preset == "all-astra" else mode
        if model is None and work in SMALL and config.preset == "astra-adaptive":
            model = resolve_family(models, "terra" if family == "luna" else "luna", effort)
            model_source = "alternate_small_family"
    if not is_valid_model_id(model) or effort not in models.get(model, ()):
        raise ValueError("no compatible host pair for this assignment and its locks")
    if config.preset == "all-astra" and family_of(model) != "astra":
        raise ValueError("all-astra conflicts with the required model")
    if model_source == "alternate_small_family":
        reason += ". Preferred family unavailable, using the approved small-task alternative"
    elif model_source in (mode, "all-astra") and model != PREFERENCES[family][0]:
        reason += ". First-choice version unavailable, using a compatible approved version"
        model_source = "alternate_version"
    return (dict(model=model, effort=effort), dict(model=model_source, effort=effort_source), reason)


def choose(work, session, models, config, *, override=None):
    """Return the exact compatible pair for a new assignment."""
    return _selection(work, session, models, config, override)[0]


def recommendation(work, agent, session, models, config, *, write=False, override=None):
    """Return a proposal. Loaded bindings and current authority are checked separately."""
    extra = host_role_intents(session)
    if not isinstance(agent, str) or agent not in role_intents() and agent not in extra:
        raise ValueError("unknown bundled role or missing host evidence for a custom role")
    intent = role_intents().get(agent, extra.get(agent))
    if type(write) is not bool or write and (intent == "read-only" or work in READS):
        raise ValueError("read-only assignment cannot receive writes")
    if agent in extra:
        if write and session.get("writable") is not True:
            raise ValueError("host writes are unconfirmed")
        if work in REVIEWS and intent != "read-only" and session.get("read_only_enforced") is not True:
            raise ValueError("write-capable host reviewer needs enforced read-only access")
    settings, selection, reason = _selection(work, session, models, config, override)
    row = dict(agent=agent, work=work, write=write, settings=settings, selection=selection,
               reason=reason, runtime_observed=False)
    if agent in extra:
        row["role_intent"] = intent
    return row
