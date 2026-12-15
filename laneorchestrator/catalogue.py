"""Host capabilities and versioned preferences. No catalogue entry grants access."""
from __future__ import annotations

import re
from typing import Mapping, Optional, Sequence

from .models import REASONING_EFFORTS, is_valid_model_id

# Deliberate starting preferences. Other generations are usable by exact choice
# but do not become automatic defaults through lexical or numeric sorting.
PREFERENCES = {
    "astra": ("gpt-6.3-astra", "gpt-6.2-astra", "gpt-6-astra"),
    "sol": ("gpt-6.2-sol", "gpt-6.1-sol", "gpt-6-sol", "gpt-5.6-sol"),
    "terra": ("gpt-6.1-terra", "gpt-5.6-terra"),
    "luna": ("gpt-6-luna", "gpt-5.6-luna"),
}
MODES = ("ultra", "persistent")
LEVELS = tuple(e for e in REASONING_EFFORTS if e not in MODES)
PRESETS = ("astra-adaptive", "all-astra", "manual", "selected")
_FAMILY = re.compile(r"gpt-[0-9]+(?:\.[0-9]+)?-(astra|sol|terra|luna)")
_OPTION = re.compile(r"[a-z][a-z0-9_-]{0,63}")


def family_of(model: str) -> Optional[str]:
    match = _FAMILY.fullmatch(model)
    return match.group(1) if match else None


def resolve_family(models: Mapping[str, Sequence[str]], family: str, effort: str) -> Optional[str]:
    """Return an eligible exact ID, without ever changing the requested effort."""
    return next((m for m in PREFERENCES[family] if effort in models.get(m, ())), None)


def validate_host_models(models: object) -> Mapping[str, Sequence[str]]:
    """Reject malformed snapshots, ignore well-formed future effort names."""
    if not isinstance(models, Mapping) or not 1 <= len(models) <= 128:
        raise ValueError("host models must contain 1 to 128 model entries")
    supported = {}
    for model, efforts in models.items():
        if not is_valid_model_id(model):
            raise ValueError("host catalog contains an invalid model identifier")
        if not isinstance(efforts, (list, tuple)) or not 1 <= len(efforts) <= 32:
            raise ValueError("host model must declare its supported thinking levels")
        if any(not isinstance(e, str) or not _OPTION.fullmatch(e) for e in efforts):
            raise ValueError("host catalog contains an invalid thinking level")
        if len(set(efforts)) != len(efforts):
            raise ValueError("host catalog contains duplicate thinking levels")
        known = tuple(e for e in REASONING_EFFORTS if e in efforts)
        if known:
            supported[model] = known
    if not supported:
        raise ValueError("host catalog contains no supported thinking levels")
    return supported


def normalise_catalogue(payload: object, *, required_inputs=("text",)) -> Mapping[str, Sequence[str]]:
    """Accept compact launch options, CLI snapshots or complete App Server pages."""
    if isinstance(payload, dict) and (
        isinstance(payload.get("result"), dict) or
        any(isinstance(payload.get(k), list) and payload[k] and isinstance(payload[k][0], dict)
            for k in ("models", "data"))
    ):
        from .host import parse_catalogue
        payload = parse_catalogue(payload, required_inputs=required_inputs)
    elif tuple(required_inputs) != ("text",):
        raise ValueError("input modality requires host capability metadata")
    return validate_host_models(payload)


def describe(models: Mapping[str, Sequence[str]]) -> dict:
    return {
        model: {"efforts": [e for e in options if e in LEVELS],
                "modes": [e for e in options if e in MODES],
                "family": family_of(model), "automatic": model in PREFERENCES.get(family_of(model), ())}
        for model, options in models.items()
    }
