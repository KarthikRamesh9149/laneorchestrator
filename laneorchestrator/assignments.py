"""Per-assignment choices shared by core profiles and bundled specialists."""
from __future__ import annotations

from functools import lru_cache
import re
from types import MappingProxyType

from .catalogue import LEVELS, PREFERENCES, family_of, resolve_family
from .models import is_valid_model_id
from .profiles import render_profiles
from .voltagent import render_pack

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


def _role_for(work):
    if work in REVIEWS:
        return "independent_reviewer"
    return "small_task_executor" if work in SMALL else "main_implementer"


def choose(work, session, models, config, *, override=None):
    """Resolve locks independently. An override is an explicit user selection."""
    if not isinstance(work, str) or work not in START:
        raise ValueError("unknown assignment type")
    active = session.get("active")
    if (not isinstance(active, dict) or set(active) != {"model", "effort"}
            or not is_valid_model_id(active["model"]) or active["effort"] not in LEVELS):
        raise ValueError("worker selection requires an active single-agent pair")
    if override is None:
        override = {}
    if not isinstance(override, dict) or set(override) - {"model", "effort"}:
        raise ValueError("invalid explicit selection")
    family, effort, _ = START[work]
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
    elif not allowed["effort"]:
        effort = active["effort"]
    elif manual:
        effort = manual.reasoning_effort
    if effort not in LEVELS:
        raise ValueError("worker requires an ordinary reasoning effort")
    if "model" in override:
        model = override["model"]
    elif not allowed["model"]:
        model = active["model"]
    elif manual:
        model = manual.model
    elif family_of(active["model"]) == family and effort in models.get(active["model"], ()):
        model = active["model"]
    else:
        model = resolve_family(models, family, effort)
        if model is None and work in SMALL and config.preset == "astra-adaptive":
            model = resolve_family(models, "terra" if family == "luna" else "luna", effort)
    if not is_valid_model_id(model) or effort not in models.get(model, ()):
        raise ValueError("no compatible host pair for this assignment and its locks")
    if config.preset == "all-astra" and family_of(model) != "astra":
        raise ValueError("all-astra conflicts with the required model")
    return dict(model=model, effort=effort)


def recommendation(work, agent, session, models, config, *, write=False, override=None):
    """Return a proposal. Loaded bindings and current authority are checked separately."""
    if not isinstance(agent, str) or agent not in role_intents():
        raise ValueError("unknown bundled role")
    if type(write) is not bool or write and (role_intents()[agent] == "read-only" or work in READS):
        raise ValueError("read-only assignment cannot receive writes")
    settings = choose(work, session, models, config, override=override)
    family, level, reason = START[work]
    if (settings["model"], settings["effort"]) != (PREFERENCES[family][0], level):
        reason += ". Choice reflects active settings, explicit preferences or host availability"
    return dict(agent=agent, work=work, write=write, settings=settings,
                reason=reason, runtime_observed=False)
