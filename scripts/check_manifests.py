#!/usr/bin/env python3
"""Check our portable and Codex manifests against the public submission limits.

This is intentionally stricter than the general schemas. This product has two
skills, runs locally and ships no hooks, app references, servers or credentials.
OpenAI uses the entire inline extension instead of merging the Codex fallback.
See https://developers.openai.com/plugins/deploy/submission-errors and
https://developers.openai.com/plugins/deploy/desktop-only.
"""

from __future__ import annotations

import argparse
import os
import re
import stat
import struct
import sys
import unicodedata
import zlib
from pathlib import Path
from typing import Any, List, Optional, Sequence

if __package__ in (None, ""):
    sys.path.insert(0, os.fspath(Path(__file__).resolve().parents[1]))

from laneorchestrator.security import (
    DuplicateJSONKeyError,
    parse_json_object,
    read_regular_nofollow,
)

NAME = "laneorchestrator"
AUTHOR = "Karthik Ramesh"
AUTHOR_URL = "https://github.com/KarthikRamesh9149"
REPOSITORY = AUTHOR_URL + "/" + NAME
SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
COMPATIBILITY = ".codex-plugin/plugin.json"
MARKETPLACE = ".agents/plugins/marketplace.json"
SKILLS = (NAME, NAME + "-setup")
ONBOARDING = "./skills/laneorchestrator-setup/SKILL.md"
ASSETS = {
    "logo": "./assets/logo.png",
    "logoDark": "./assets/logo-dark.png",
    "composerIcon": "./assets/icon.png",
    "composerIconDark": "./assets/icon-dark.png",
}
LISTING_LINKS = {
    "websiteURL": REPOSITORY + "#readme",
    "supportURL": REPOSITORY + "/blob/main/SUPPORT.md",
    "privacyPolicyURL": REPOSITORY + "/blob/main/PRIVACY.md",
    "termsOfServiceURL": REPOSITORY + "/blob/main/TERMS.md",
}
MAX_MANIFEST_BYTES = 1024 * 1024
MAX_IMAGE_BYTES = 5 * 1024 * 1024


def read_component(root: Path, name: str, limit: int = MAX_MANIFEST_BYTES) -> bytes:
    """Only read an allowlisted relative path through real directories."""
    if not name or "\\" in name or ":" in name or any(
        part in ("", ".", "..") for part in name.split("/")
    ):
        raise ValueError("unsafe package path")
    current = root
    for part in name.split("/"):
        if not stat.S_ISDIR(current.lstat().st_mode):
            raise ValueError("unsafe package directory")
        current = current / part
    if current.lstat().st_nlink != 1:
        raise ValueError("package files must have a single link")
    return read_regular_nofollow(current, limit)


def _load(root: Path, relative: str, errors: List[str]) -> Any:
    try:
        return parse_json_object(read_component(root, relative).decode("utf-8"))
    except FileNotFoundError:
        errors.append(f"{relative}: missing")
    except DuplicateJSONKeyError as error:
        errors.append(f"{relative}: {error}")
    except (OSError, ValueError, RecursionError):
        errors.append(f"{relative}: invalid JSON")
    return None


def valid_text(value: object, maximum: int, *, multiline: bool = False) -> bool:
    return (
        isinstance(value, str) and 0 < len(value) <= maximum and bool(value.strip())
        and all(
            (multiline and character == "\n")
            or unicodedata.category(character) not in ("Cc", "Cf", "Cs", "Zl", "Zp")
            for character in value
        )
    )


def _labels(values: object, count: int, maximum: int, *, prompts: bool = False) -> bool:
    if not isinstance(values, list) or not 1 <= len(values) <= count:
        return False
    seen = set()
    for value in values:
        if not valid_text(value, maximum):
            return False
        normal = " ".join(unicodedata.normalize("NFKC", value).casefold().split())
        if normal in seen or (prompts and ("@" in normal or "$laneorchestrator " not in normal)):
            return False
        seen.add(normal)
    return True


def _luminance(color: str) -> float:
    def linear(channel: int) -> float:
        c = channel / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return sum(linear(c) * w for c, w in zip(bytes.fromhex(color[1:]), (0.2126, 0.7152, 0.0722)))


def _contrasts(color: object, background: str) -> bool:
    if not isinstance(color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        return False
    dark, light = sorted((_luminance(color), _luminance(background)))
    return (light + 0.05) / (dark + 0.05) >= 2


def check_png(data: bytes, expected: int, height: Optional[int] = None) -> None:
    """Check a square brand PNG or an explicitly dimensioned source poster."""
    height = expected if height is None else height
    if len(data) > MAX_IMAGE_BYTES or not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("invalid PNG signature or size")
    offset = 8
    compressed = bytearray()
    stride = 0
    chunks = 0
    while offset + 12 <= len(data):
        length, kind = struct.unpack_from(">I4s", data, offset)
        end = offset + 8 + length
        chunks += 1
        if chunks > 1024 or end + 4 > len(data):
            raise ValueError("invalid PNG chunk bounds")
        if zlib.crc32(data[offset + 4:end]) != struct.unpack_from(">I", data, end)[0]:
            raise ValueError("invalid PNG checksum")
        payload = data[offset + 8:end]
        offset = end + 4
        if chunks == 1:
            if kind != b"IHDR" or length != 13:
                raise ValueError("missing PNG header")
            w, h, depth, color, method, filtering, interlace = struct.unpack(">IIBBBBB", payload)
            if (w, h) != (expected, height) or not (48 <= w <= 4096 and 48 <= h <= 4096):
                raise ValueError(f"expected a {expected} by {height} PNG")
            if depth != 8 or color not in (2, 6) or method or filtering or interlace:
                raise ValueError("unsupported PNG format")
            stride = 1 + w * (3 if color == 2 else 4)
        elif kind == b"IDAT":
            compressed.extend(payload)
        elif kind == b"IEND" and not length and offset == len(data) and compressed:
            size = stride * height
            inflater = zlib.decompressobj()
            pixels = inflater.decompress(compressed, size + 1)
            if (
                len(pixels) != size or not inflater.eof or inflater.unused_data
                or inflater.unconsumed_tail or max(pixels[::stride]) > 4
            ):
                raise ValueError("invalid PNG scanlines")
            return
        else:
            raise ValueError("unexpected PNG chunk or trailing data")
    raise ValueError("incomplete PNG")


def _check_listing(ui: dict, errors: List[str]) -> None:
    lengths = {"displayName": 30, "shortDescription": 30, "longDescription": 4000, "developerName": 80}
    fixed = {
        "category": "Developer Tools", "displayName": "LaneOrchestrator", "developerName": AUTHOR,
        **LISTING_LINKS, **ASSETS,
    }
    fields = set(fixed) | set(lengths) | {"brandColor", "brandColorDark", "capabilities", "defaultPrompt"}
    if set(ui) != fields:
        errors.append("interface: missing or unexpected directory field")
    for field, expected in fixed.items():
        if ui.get(field) != expected:
            errors.append(f"interface.{field}: expected canonical value")
    for field, maximum in lengths.items():
        if not valid_text(ui.get(field), maximum, multiline=field == "longDescription"):
            errors.append(f"interface.{field}: invalid text or exceeds {maximum} characters")
    for field, background in (("brandColor", "#FFFFFF"), ("brandColorDark", "#212121")):
        if not _contrasts(ui.get(field), background):
            errors.append(f"interface.{field}: expected #RRGGBB with at least 2:1 contrast")
    if not _labels(ui.get("capabilities"), 20, 120):
        errors.append("interface.capabilities: invalid capability list")
    if not _labels(ui.get("defaultPrompt"), 3, 128, prompts=True):
        errors.append("interface.defaultPrompt: invalid or duplicate starter prompt")


def _check_identity(public: dict, compatibility: dict, errors: List[str]) -> None:
    fixed = {
        "name": NAME, "author": {"name": AUTHOR, "url": AUTHOR_URL},
        "homepage": REPOSITORY + "#readme", "repository": REPOSITORY, "license": "MIT",
    }
    identity = set(fixed) | {"version", "description", "keywords"}
    if set(public) != identity | {"$schema", "extensions"} or public.get("$schema") != SCHEMA:
        errors.append("plugin.json: invalid portable schema or unexpected field")
    for field, value in fixed.items():
        if public.get(field) != value:
            errors.append(f"plugin.json: invalid {field}")
    version = public.get("version")
    if not valid_text(version, 64) or not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", version):
        errors.append("plugin.json: invalid version")
    if not valid_text(public.get("description"), 4000, multiline=True):
        errors.append("plugin.json: invalid description")
    if not _labels(public.get("keywords"), 25, 120):
        errors.append("plugin.json: invalid keywords")

    extensions = public.get("extensions")
    settings = extensions.get("com.openai") if isinstance(extensions, dict) else None
    if (
        not isinstance(settings, dict) or set(extensions) != {"com.openai"}
        or set(settings) != {"interface", "onboardingSkill", "requires_local_executor"}
        or settings.get("onboardingSkill") != ONBOARDING
        or settings.get("requires_local_executor") is not True
        or not isinstance(settings.get("interface"), dict)
    ):
        errors.append("plugin.json: invalid desktop skills-only extension or onboarding path")
        return
    ui = settings["interface"]
    _check_listing(ui, errors)
    expected = {field: public.get(field) for field in identity}
    expected.update({
        "interface": ui, "skills": "./skills/", "requires_local_executor": True,
        "extensions": {"com.openai": {"onboardingSkill": ONBOARDING}},
    })
    if compatibility != expected or compatibility.get("requires_local_executor") is not True:
        errors.append(f"{COMPATIBILITY}: inconsistent or unsupported compatibility settings")


def check_manifests(root: Path, *, marketplace: bool = True) -> List[str]:
    """Check the checkout, or an extracted directory plugin without a marketplace."""
    root = Path(root)
    errors: List[str] = []
    public = _load(root, "plugin.json", errors)
    compatibility = _load(root, COMPATIBILITY, errors)
    catalog = _load(root, MARKETPLACE, errors) if marketplace else None
    if errors:
        return sorted(errors)
    _check_identity(public, compatibility, errors)
    try:
        package = read_component(root, "laneorchestrator/__init__.py").decode("utf-8")
        versions = re.findall(r'^__version__\s*=\s*"([^"]+)"\s*$', package, re.MULTILINE)
        if versions != [public.get("version")]:
            errors.append("plugin.json: package version mismatch")
    except (OSError, ValueError):
        errors.append("laneorchestrator/__init__.py: missing or unsafe package version")
    if marketplace:
        entries = catalog.get("plugins")
        if (
            catalog.get("name") != NAME or not isinstance(entries, list) or len(entries) != 1
            or not isinstance(entries[0], dict) or entries[0].get("name") != NAME
            or entries[0].get("source") != {"source": "local", "path": "."}
        ):
            errors.append(f"{MARKETPLACE}: expected one repository-local plugin")
    for skill in SKILLS:
        relative = f"skills/{skill}/SKILL.md"
        try:
            read_component(root, relative)
        except (OSError, ValueError):
            errors.append(f"{relative}: missing or unsafe skill")
    for key, value in ASSETS.items():
        try:
            check_png(read_component(root, value[2:], MAX_IMAGE_BYTES), 512 if key.startswith("logo") else 128)
        except (OSError, ValueError, zlib.error):
            errors.append(f"{value}: missing, unsafe or invalid PNG")
    return sorted(errors)


def main(argv: Sequence[str] = None) -> int:
    parser = argparse.ArgumentParser(description="Validate plugin manifests.")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    errors = check_manifests(args.root)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
