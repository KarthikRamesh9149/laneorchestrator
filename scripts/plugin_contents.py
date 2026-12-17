"""Explicit desktop-plugin contents and offline checks shared by build and verify."""

from __future__ import annotations

import ast
import hashlib
import json
import os
import posixpath
import re
import stat
from pathlib import Path
from typing import Dict, Mapping, Set
from urllib.parse import urlsplit

from laneorchestrator.config import DEFAULT_ROLES
from laneorchestrator.models import EffectiveConfig
from laneorchestrator.profiles import PROFILE_NAMES, render_profiles
from laneorchestrator.voltagent import (
    PACK_AGENT_COUNT,
    UPSTREAM_COMMIT,
    UPSTREAM_LICENSE_SHA256,
    UPSTREAM_REPOSITORY,
    UPSTREAM_TREE_SHA256,
)
from scripts.build_release import _validate_canonical_name
from scripts.check_docs import LOCAL_PATH, SECRET
from scripts.check_manifests import (
    ASSETS,
    COMPATIBILITY,
    MAX_IMAGE_BYTES,
    NAME,
    REPOSITORY,
    SKILLS,
    check_manifests,
    read_component,
    valid_text,
)

# Product budgets, deliberately smaller than the portal's 100 MB / 5,000
# entry / 512 MiB extraction limits. No recursive copy of the checkout.
MAX_BYTES = 8 * 1024 * 1024
MAX_FILES = 320
UPSTREAM = "agents/voltagent-upstream/"
MODULES = """
__init__ __main__ activation adaptive assignments benchmark catalogue cli config diagnostics discovery
dispatch doctor focus handoff host ledger models operating orchestration plans profiles routing
security setup usage voltagent workflow
""".split()
RUNTIME = {f"laneorchestrator/{module}.py" for module in MODULES}
SKILL_FILES = {
    f"skills/{skill}/{suffix}" for skill in SKILLS for suffix in ("SKILL.md", "agents/openai.yaml")
} | {
    f"skills/{NAME}/references/{guide}.md"
    for guide in ("brief-template", "dispatch", "lifecycle", "routing-policy")
} | {
    f"skills/{NAME}/scripts/{script}.py" for script in ("catalog", "orchestrate", "route")
} | {"skills/laneorchestrator-setup/scripts/onboard.py"}
FILES = {
    "plugin.json", COMPATIBILITY, "LICENSE", "NOTICE", "PRIVACY.md", "TERMS.md",
    "SUPPORT.md", "SECURITY.md", "docs/routing-v3.md", "docs/ledger.md", "docs/onboarding.md",
    "docs/operating-modes.md", "docs/removal.md",
    UPSTREAM + "LICENSE",
    *(path[2:] for path in ASSETS.values()), *(f"agents/{name}" for name in PROFILE_NAMES),
} | RUNTIME | SKILL_FILES
# Review additions to the runtime import surface. In particular, these modules
# need no SDK, package manager, network client or telemetry dependency.
STDLIB = frozenset("""
__future__ argparse base64 binascii collections contextlib copy dataclasses decimal enum fcntl
functools hashlib hmac inspect json math os pathlib random re secrets selectors signal sqlite3
stat subprocess sys tempfile time traceback types typing unicodedata
""".split())
_SENSITIVE = re.compile(
    r"(?i)(?:[a-z]:[\\/]+users[\\/]|/(?:private/)?(?:users|home|root|var/folders|tmp)/|"
    r"\b(?:github_pat_|sk-(?:proj-|svcacct-)?|sk_(?:live|test)_|glpat-|xox[baprs]-)[a-z0-9_-]{16,}|"
    r"https?://[^\s/]+@|(?:api[_-]?key|password|secret)[\"']?\s*[:=]\s*[\"'][a-z0-9._~+/=-]{12,}[\"'])"
)
_LINK = re.compile(r"(!?\[[^\]\n]*\]\()([^)\n]+)\)")


class PluginError(ValueError):
    """An input violates the LaneOrchestrator plugin contract."""


def _scalar(raw: str) -> str:
    # Accept only the simple, unambiguous YAML subset used by our skills.
    if raw.startswith('"'):
        value = json.loads(raw)
    elif re.fullmatch(r"[a-zA-Z][^\r\n#]*", raw) and ": " not in raw and not raw.endswith(":"):
        value = raw
    else:
        raise PluginError("unsupported skill YAML scalar")
    if not valid_text(value, 1024) or (not raw.startswith('"') and value.lower() in {
        "true", "false", "null", "on", "off", "yes", "no",
    }):
        raise PluginError("invalid skill text")
    return value


def _check_skill(skill: str, document: str, agent: str) -> None:
    front = re.fullmatch(r"---\nname: ([^\n]+)\ndescription: ([^\n]+)\n---\n(.*)", document, re.DOTALL)
    if (
        front is None or _scalar(front[1]) != skill or len(f"{NAME}:{skill}") > 64
        or not _scalar(front[2]) or not front[3].strip()
    ):
        raise PluginError(f"{skill}: invalid SKILL.md identity, front matter or instructions")
    fields = {}
    section = ""
    for line in agent.splitlines():
        if line in ("interface:", "policy:") and line not in fields:
            section = line
            fields[section] = {}
            continue
        match = re.fullmatch(r"  ([a-z_]+): (.+)", line)
        if not match or not section or match[1] in fields[section]:
            raise PluginError(f"{skill}: invalid or duplicate agent field")
        fields[section][match[1]] = match[2]
    ui = fields.get("interface:", {})
    if set(ui) != {"display_name", "short_description", "default_prompt"}:
        raise PluginError(f"{skill}: invalid skill interface")
    for value in ui.values():
        _scalar(value)
    if not re.search(r"\$" + re.escape(skill) + r"(?![\w-])", _scalar(ui["default_prompt"])):
        raise PluginError(f"{skill}: default prompt does not invoke the packaged skill")
    if "policy:" in fields and fields["policy:"] not in (
        {"allow_implicit_invocation": "true"}, {"allow_implicit_invocation": "false"},
    ):
        raise PluginError(f"{skill}: invalid skill policy")


def _check_imports(name: str, text: str) -> None:
    try:
        source = ast.parse(text, filename=name)
    except (SyntaxError, RecursionError) as error:
        raise PluginError(f"{name}: invalid Python") from error
    for node in ast.walk(source):
        if isinstance(node, ast.ImportFrom):
            if node.level > 1:
                raise PluginError(f"{name}: invalid relative import")
            if node.module is None:
                modules = ["laneorchestrator." + item.name for item in node.names if item.name != "__version__"]
            else:
                modules = [("laneorchestrator." if node.level else "") + node.module]
        elif isinstance(node, ast.Import):
            modules = [item.name for item in node.names]
        else:
            continue
        for module in modules:
            if module in STDLIB or module == "laneorchestrator":
                continue
            if module.replace(".", "/") + ".py" not in RUNTIME:
                raise PluginError(f"{name}: import outside reviewed plugin runtime")


def _markdown(root: Path, name: str, text: str, names: Set[str], *, packaged: bool) -> str:
    """Keep local runtime links. Point omitted contributor guides at their public copies."""
    def replace(match: re.Match) -> str:
        target = match[2]
        path, _, fragment = target.partition("#")
        if not path:
            return match[0]
        url = urlsplit(path)
        if url.scheme == "https" and url.hostname and url.username is None:
            return match[0]
        if url.scheme or url.netloc or not re.fullmatch(r"[a-zA-Z0-9_./-]+", path) or path.startswith("/"):
            raise PluginError(f"{name}: unsafe documentation link")
        relative = posixpath.normpath(posixpath.join(posixpath.dirname(name), path))
        if relative in names:
            return match[0]
        if packaged or not re.fullmatch(r"docs/[a-z0-9-]+\.md", relative):
            raise PluginError(f"{name}: broken package reference")
        read_component(root, relative)
        anchor = "#" + fragment if fragment else ""
        return f"{match[1]}{REPOSITORY}/blob/main/{relative}{anchor})"

    return _LINK.sub(replace, text)


def _upstream_profiles(root: Path) -> Set[str]:
    directory = root / UPSTREAM / "profiles"
    for parent in (root / "agents", root / UPSTREAM, directory):
        if not stat.S_ISDIR(parent.lstat().st_mode):
            raise PluginError("unsafe upstream profile directory")
    profiles = set()
    with os.scandir(directory) as entries:
        for entry in entries:
            if len(profiles) >= PACK_AGENT_COUNT or not re.fullmatch(r"[a-z0-9][a-z0-9.-]*\.toml", entry.name):
                raise PluginError("unexpected upstream profile")
            profiles.add(UPSTREAM + "profiles/" + entry.name)
    if len(profiles) != PACK_AGENT_COUNT:
        raise PluginError("missing upstream profile")
    return profiles


def _check_profiles(members: Mapping[str, bytes], profiles: Set[str]) -> None:
    templates = render_profiles(EffectiveConfig(1, DEFAULT_ROLES, "defaults"))
    if any(members["agents/" + name] != data for name, data in templates.items()):
        raise PluginError("bundled core profile does not match the runtime template")
    if hashlib.sha256(members[UPSTREAM + "LICENSE"]).hexdigest() != UPSTREAM_LICENSE_SHA256:
        raise PluginError("bundled upstream license does not match the pinned source")
    digest = hashlib.sha256()
    for name in sorted(profiles):
        digest.update(name[len(UPSTREAM):].encode("ascii") + b"\0")
        digest.update(hashlib.sha256(members[name]).hexdigest().encode("ascii") + b"\n")
    if digest.hexdigest() != UPSTREAM_TREE_SHA256:
        raise PluginError("bundled profiles do not match the pinned upstream source")
    if not all(item.encode() in members["NOTICE"] for item in (UPSTREAM_COMMIT, UPSTREAM_REPOSITORY, "MIT")):
        raise PluginError("missing upstream provenance in NOTICE")
    if not all(item in members["LICENSE"] for item in (
        b"MIT License", b"Karthik Ramesh", b"Permission is hereby granted", b"THE SOFTWARE IS PROVIDED",
    )):
        raise PluginError("missing MIT license terms")


def plugin_members(root: Path, *, packaged: bool = False) -> Dict[str, bytes]:
    """Capture exactly the reviewed files and validate either source or extraction."""
    root = Path(root)
    errors = check_manifests(root, marketplace=not packaged)
    if errors:
        raise PluginError("\n".join(errors))
    profiles = _upstream_profiles(root)
    names = FILES | profiles
    if len(names) > MAX_FILES:
        raise PluginError("plugin exceeds file count budget")
    if len({name.casefold() for name in names}) != len(names):
        raise PluginError("plugin contains a case-insensitive name collision")
    members = {}
    size = 0
    for name in sorted(names):
        _validate_canonical_name(name)
        if not name.isascii() or name.count("/") >= 20 or len(name) > 240:
            raise PluginError("unsafe plugin member name")
        limit = MAX_IMAGE_BYTES if name.endswith(".png") else 1024 * 1024
        data = read_component(root, name, limit)
        if not data:
            raise PluginError(f"{name}: empty package member")
        if not name.endswith(".png"):
            text = data.decode("utf-8")
            if "\x00" in text or SECRET.search(text) or LOCAL_PATH.search(text) or _SENSITIVE.search(text):
                raise PluginError(f"{name}: binary, private path or credential-like content")
            if name.endswith(".py"):
                _check_imports(name, text)
            if name.endswith(".md"):
                data = _markdown(root, name, text, names, packaged=packaged).encode("utf-8")
        size += len(data)
        if size > MAX_BYTES:
            raise PluginError("plugin exceeds byte budget")
        members[name] = data
    _check_profiles(members, profiles)
    for skill in SKILLS:
        _check_skill(
            skill,
            members[f"skills/{skill}/SKILL.md"].decode(),
            members[f"skills/{skill}/agents/openai.yaml"].decode(),
        )
    return members
