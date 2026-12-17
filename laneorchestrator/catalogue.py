"""Host capabilities and versioned preferences. No catalogue entry grants access."""
from __future__ import annotations

import hashlib
import json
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


def _validated_options(models):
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
        supported[model] = tuple(efforts)
    return supported


def validate_host_models(models: object) -> Mapping[str, Sequence[str]]:
    """Reject malformed snapshots, ignore well-formed future effort names."""
    supported = {model: tuple(e for e in REASONING_EFFORTS if e in options)
                 for model, options in _validated_options(models).items()
                 if any(e in REASONING_EFFORTS for e in options)}
    if not supported:
        raise ValueError("host catalog contains no supported thinking levels")
    return supported


class _Catalogue(dict):
    """Keep reduced discovery evidence with the backwards-compatible pair map."""

    def __init__(self, source, provider, rows):
        super().__init__(validate_host_models({name: row["efforts"] for name, row in rows.items()}))
        self.source = source
        self.provider = provider
        self.rows = rows


def _snapshot(payload, required_inputs):
    if isinstance(payload, _Catalogue):
        if validate_host_models({key: row["efforts"] for key, row in payload.rows.items()}) != payload:
            raise ValueError("catalogue changed after discovery")
        rows = payload.rows
        if tuple(required_inputs) != ("text",):
            if payload.source == "compact":
                raise ValueError("input modality requires host capability metadata")
            from .host import _options
            required = set(_options(required_inputs))
            rows = {name: row for name, row in rows.items() if required.issubset(row["inputs"])}
        return payload.source, payload.provider, rows
    if isinstance(payload, dict) and (
        isinstance(payload.get("result"), dict) or
        any(isinstance(payload.get(k), list) and payload[k] and isinstance(payload[k][0], dict)
            for k in ("models", "data"))
    ):
        from .host import catalogue_snapshot
        return catalogue_snapshot(payload, required_inputs=required_inputs)
    if tuple(required_inputs) != ("text",):
        raise ValueError("input modality requires host capability metadata")
    rows = {model: dict(efforts=efforts, inputs=None, input_source="unknown", default=None)
            for model, efforts in _validated_options(payload).items()}
    return "compact", None, rows


def normalise_catalogue(payload: object, *, required_inputs=("text",)) -> Mapping[str, Sequence[str]]:
    """Accept compact launch options, CLI snapshots or complete App Server pages."""
    return _Catalogue(*_snapshot(payload, required_inputs))


def capability_report(payload: object) -> dict:
    """Describe advertised capabilities without emitting prompts, prose or prices."""
    source, provider, rows = _snapshot(payload, ("text",))
    metadata = {}
    for name, row in rows.items():
        efforts = row["efforts"]
        metadata[name] = dict(
            efforts=[e for e in LEVELS if e in efforts],
            modes=[e for e in MODES if e in efforts],
            unrecognised_options=sorted(e for e in efforts if e not in REASONING_EFFORTS),
            default=row["default"],
            inputs=sorted(row["inputs"]) if row["inputs"] is not None else None,
            input_source=row["input_source"],
            automatic=name in PREFERENCES.get(family_of(name), ()),
        )
    canonical = json.dumps([source, provider, metadata], sort_keys=True, separators=(",", ":"))
    return dict(source=source, provider=provider, visible_models=len(rows), metadata=metadata,
                digest=hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
                provenance="caller_supplied", freshness_verified=False, runtime_observed=False)


def bind_capabilities(session, models):
    """Bind provider and image eligibility to reduced evidence for planning and replay."""
    if not models:
        if not isinstance(models, Mapping):
            raise ValueError("expected a mapping of host models")
        return session, {}, dict(source="none", provider=None, visible_models=0, digest=None,
                                 provenance="unavailable", freshness_verified=False, runtime_observed=False)
    models = models if isinstance(models, _Catalogue) else normalise_catalogue(models)
    report = capability_report(models)
    metadata = report.pop("metadata")
    if report["provider"] is not None:
        if session.get("provider", report["provider"]) != report["provider"]:
            raise ValueError("model catalogue provider conflicts with current session")
        session = dict(session, provider=report["provider"])
    if report["source"] != "compact":
        images = {model for model, data in metadata.items() if "image" in data["inputs"]}
        session = dict(session, image_models=sorted(images.intersection(session.get("image_models", images))))
    return session, validate_host_models(models), report


def describe(models: Mapping[str, Sequence[str]]) -> dict:
    return {
        model: {"efforts": [e for e in options if e in LEVELS],
                "modes": [e for e in options if e in MODES],
                "family": family_of(model), "automatic": model in PREFERENCES.get(family_of(model), ())}
        for model, options in models.items()
    }
