"""Optional, scoped activation of the pinned specialist profiles.

A preview can create private review/plan state. It never creates the agents
directory or installs profiles. The approved review, including any project
signals, is reconstructed from trusted sources before publication.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import secrets
import stat
from typing import Mapping, Optional, Sequence, Tuple

from . import __version__
from .config import ensure_private_directory
from .diagnostics import CommandResult, command_result
from .plans import (
    PLAN_TTL_SECONDS, MutationPlan, Operation, PlanError, approval_digest,
    consume_plan, create_plan, discard_plan, load_plan, validate_json_nesting,
)
from .profiles import _ensure_private_child, _identity_hash, _locked_roots, _observation, _read_optional
from .security import (
    SecurityError, create_private_file_at_locked, open_owned_directory_nofollow,
    open_parent_directory_nofollow, parse_json_object, platform_mutation_supported,
    read_directory_nofollow,
)
from .voltagent import (
    PACK_AGENT_COUNT, PACK_PREFIX, UPSTREAM_COMMIT, UPSTREAM_REPOSITORY, PackError,
    _ProfileVersions, _destination_hash_at, _manifest_hashes, _publish_profiles,
    _render_versions, _sha256, verified_license,
)

TIERS = ("essential", "recommended", "complete", "custom")
ACTIONS = ("install", "update", "uninstall")
PLAN_KIND = "specialists.activation.v1"
PLANS = "activation-plans"
REVIEWS = "activation-reviews"
MAX_REVIEW_BYTES = 4 * 1024 * 1024
MAX_RECOMMENDATIONS = 8
GROUPS = {
    "quality": ("code-reviewer", "test-automator", "debugger"),
    "web": ("frontend-developer", "typescript-pro", "accessibility-tester", "browser-debugger"),
    "backend": ("backend-developer", "api-designer", "database-optimizer"),
    "python": ("python-pro", "fastapi-developer", "django-developer"),
    "data": ("data-analyst", "data-engineer", "sql-pro"),
    "mobile": ("mobile-app-developer", "swift-expert", "kotlin-specialist"),
    "infra": ("docker-expert", "terraform-engineer", "devops-engineer"),
    "docs": ("technical-writer", "documentation-engineer"),
    "security": ("security-auditor", "security-engineer"),
}
# Only these literal, top-level regular filenames are inspected. Nothing in
# the project is parsed, imported or executed, including package manifests.
_MARKERS = {
    "pyproject.toml": ("python-pro",),
    "requirements.txt": ("python-pro",),
    "tsconfig.json": ("typescript-pro",),
    "package.json": ("javascript-pro", "frontend-developer"),
    "Cargo.toml": ("rust-engineer",),
    "go.mod": ("golang-pro",),
    "Package.swift": ("swift-expert",),
    "pom.xml": ("java-architect",),
    "build.gradle.kts": ("kotlin-specialist",),
    "composer.json": ("php-pro",),
    "Gemfile": ("rails-expert",),
    "pubspec.yaml": ("flutter-expert",),
    "Dockerfile": ("docker-expert",),
    "main.tf": ("terraform-engineer",),
    "mkdocs.yml": ("technical-writer",),
}
_REVIEW_NAME = re.compile(r"[a-f0-9]{32}\.json")
_SANDBOX = re.compile(rb'^sandbox_mode = "(read-only|workspace-write)"$', re.MULTILINE)


@dataclass(frozen=True)
class Selection:
    tier: str
    action: str
    ids: Tuple[str, ...]
    project: Optional[Path] = None
    project_identity: Optional[str] = None
    signals: Tuple[str, ...] = ()


def add_arguments(parser, subparser, parser_class) -> None:
    """Use the CLI's JSON envelope and argument-error handling at every level."""
    phases = parser.add_subparsers(dest="phase", required=True, parser_class=parser_class)
    status = subparser(phases, "status")
    preview = subparser(phases, "preview")
    apply = subparser(phases, "apply")
    cancel = subparser(phases, "cancel")
    for command in (status, preview, apply, cancel):
        command.allow_abbrev = False
    for command in (status, preview):
        command.add_argument("--project", type=Path, help="absolute project root for filename-only recommendations")
    preview.add_argument("--tier", required=True, choices=TIERS)
    preview.add_argument("--action", choices=ACTIONS, default="install")
    preview.add_argument("--id", dest="ids", action="append", default=[], help="custom specialist ID, repeatable")
    preview.add_argument("--group", dest="groups", action="append", choices=tuple(GROUPS), default=[])
    preview.add_argument("--summary", action="store_true", help="keep per-file details in the exact review file")
    apply.add_argument("--token", required=True)
    apply.add_argument("--approval", required=True, help="approve:<digest> from the exact reviewed preview")
    cancel.add_argument("--token", required=True)


def _validate_path(path: Path) -> None:
    if (not path.is_absolute() or ".." in path.parts or path.anchor != os.sep
            or not os.fspath(path).isprintable()):
        raise SecurityError("use an absolute, printable path without traversal")


def _check_roots(state: Path, agents: Path) -> None:
    _validate_path(state)
    _validate_path(agents)
    if state.name != "laneorchestrator" or agents != state.parent / "agents":
        raise SecurityError("activation requires sibling state and agents directories in one Codex home")
    if state.parent == Path(os.sep):
        raise SecurityError("the filesystem root cannot be a Codex home")
    # Reject redirected state before entering any plan code, including cancel.
    # A missing state directory is normal for an essential installation.
    try:
        state.lstat()
    except FileNotFoundError:
        return
    _home_identity(state.parent)
    os.close(open_parent_directory_nofollow(state))


def _recommendations(project: Optional[Path]) -> Tuple[Tuple[str, ...], Optional[str], Tuple[str, ...]]:
    choices = ["code-reviewer", "test-automator"]
    signals = []
    identity = None
    if project is not None:
        _validate_path(project)
        descriptor = open_owned_directory_nofollow(project)
        try:
            identity = _identity_hash(os.fstat(descriptor))
            for filename, specialists in _MARKERS.items():
                try:
                    info = os.stat(filename, dir_fd=descriptor, follow_symlinks=False)
                except FileNotFoundError:
                    continue
                if (stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.geteuid()
                        and not info.st_mode & (stat.S_IWGRP | stat.S_IWOTH)):
                    signals.append(filename)
                    choices.extend(specialists)
        finally:
            os.close(descriptor)
    return tuple(dict.fromkeys(choices))[:MAX_RECOMMENDATIONS], identity, tuple(signals)


def _select(
    tier: str, action: str, available: Mapping[str, _ProfileVersions],
    ids: Sequence[str], groups: Sequence[str], project: Optional[Path],
) -> Selection:
    if tier not in TIERS or action not in ACTIONS:
        raise ValueError("unknown activation tier or action")
    if (ids or groups) and tier != "custom":
        raise ValueError("use --id and --group only with --tier custom")
    if project is not None and tier != "recommended":
        raise ValueError("--project applies only to the recommended tier")
    if tier == "essential":
        if action != "install":
            raise ValueError("essential has no specialist profiles to update or remove")
        return Selection(tier, action, ())
    if tier == "complete":
        return Selection(tier, action, tuple(sorted(available)))
    if tier == "recommended":
        chosen, identity, signals = _recommendations(project)
        if not set(chosen).issubset(available):
            raise PackError("recommended specialists are missing from the pinned pack")
        return Selection(tier, action, tuple(sorted(chosen)), project, identity, signals)
    if not ids and not groups:
        raise ValueError("custom activation needs at least one --id or --group")
    if len(ids) > PACK_AGENT_COUNT or len(groups) > len(GROUPS):
        raise ValueError("too many specialist IDs or groups")
    chosen = {item.removeprefix(PACK_PREFIX) for item in ids}
    for group in groups:
        if group not in GROUPS:
            raise ValueError("unknown specialist group")
        chosen.update(GROUPS[group])
    if not chosen.issubset(available):
        raise ValueError("unknown specialist ID. Use activate status to list the pinned IDs")
    return Selection(tier, action, tuple(sorted(chosen)))


def _ids(rendered: Mapping[str, _ProfileVersions]) -> Mapping[str, _ProfileVersions]:
    return {name[len(PACK_PREFIX):-5]: content for name, content in rendered.items()}


def _filename(identifier: str) -> str:
    return PACK_PREFIX + identifier + ".toml"


def _home_identity(home: Path) -> str:
    descriptor = open_owned_directory_nofollow(home)
    try:
        return _identity_hash(os.fstat(descriptor))
    finally:
        os.close(descriptor)


def _inspect(agents: Path, selected: Mapping[str, _ProfileVersions]):
    """Take a read-only snapshot without creating a directory or a lock."""
    observed = {}
    historical = {}
    try:
        agents.lstat()
    except FileNotFoundError:
        return None, {key: "missing" for key in selected}, historical
    descriptor = open_owned_directory_nofollow(agents)
    try:
        identity = _identity_hash(os.fstat(descriptor))
        for key, profile in selected.items():
            name = _filename(key)
            try:
                digest = _destination_hash_at(descriptor, name)
                if digest is None:
                    observed[key] = "missing"
                else:
                    match = profile.matching_bytes(digest)
                    if match is None:
                        observed[key] = "conflict"
                    elif match == profile.current:
                        observed[key] = "installed"
                    else:
                        observed[key] = "legacy"
                        historical[key] = match
            except SecurityError:
                observed[key] = "conflict"
    finally:
        os.close(descriptor)
    return identity, observed, historical


def status(state: Path, agents: Path, project: Optional[Path] = None) -> CommandResult:
    """Report disk evidence separately from what a running host has loaded."""
    supported, reason = platform_mutation_supported()
    data = {
        "phase": "status", "destination": os.fspath(agents), "tiers": TIERS,
        "platform_supported": supported, "host_loaded": "unknown",
        "model_binding": "inherit", "agent_count": PACK_AGENT_COUNT,
        "upstream_commit": UPSTREAM_COMMIT,
    }
    if not supported:
        # The bundle can be verified without POSIX mutation support. Only a
        # missing or empty destination establishes counts without inspecting
        # existing user profiles or trusting unavailable ownership evidence.
        available = _ids(_render_versions())
        data.update(available_ids=sorted(available), groups=GROUPS, reason=reason)
        empty = False
        opened = False
        try:
            with read_directory_nofollow(agents) as parent:
                opened = True
                with os.scandir(parent) as entries:
                    empty = next(entries, None) is None
        except FileNotFoundError:
            empty = not opened
        except (OSError, SecurityError):
            empty = False
        if empty:
            data.update(installed=0, legacy=0, conflicts=0, missing=len(available),
                        installed_ids=[], legacy_ids=[], conflict_ids=[])
        else:
            data.update(installed=None, legacy=None, conflicts=None, missing=None,
                        reason=reason + ". Installed profile counts are unavailable")
        return command_result("activate", data=data)
    _check_roots(state, agents)
    available = _ids(_render_versions())
    try:
        recommended, _, signals = _recommendations(project)
    except (SecurityError, OSError) as error:
        raise SecurityError(
            "Cannot safely inspect the project for recommendations. Run activate status without --project "
            "to check the installation separately. Keep existing project permissions."
        ) from error
    try:
        agents.parent.lstat()
    except FileNotFoundError:
        states = {key: "missing" for key in available}
        historical = {}
        data["home_exists"] = False
    else:
        _home_identity(agents.parent)
        _, states, historical = _inspect(agents, available)
        data["home_exists"] = True
    data.update(available_ids=sorted(available), groups=GROUPS,
                recommended_ids=sorted(recommended), signals=signals,
                legacy_mcp_ids=sorted(key for key, raw in historical.items() if b"[mcp_servers." in raw),
                legacy_model_pinned_ids=sorted(key for key, raw in historical.items() if raw == available[key].pinned))
    for item in ("installed", "legacy", "conflict", "missing"):
        matches = sorted(key for key, observed in states.items() if observed == item)
        data["conflicts" if item == "conflict" else item] = len(matches)
        if item != "missing":
            data[item + "_ids"] = matches
    return command_result("activate", data=data)


def _snapshot(agents: Path, selection: Selection, selected: Mapping[str, _ProfileVersions]):
    home_identity = _home_identity(agents.parent)
    root_identity, observed, historical = _inspect(agents, selected)
    operations = []
    changes = []
    for key, profile in selected.items():
        state = observed[key]
        if state == "conflict":
            raise PackError("specialist conflict at " + _filename(key) + ". Preserve the file and inspect activate status")
        if state == "legacy" and selection.action == "install":
            raise PackError("legacy specialist " + key + " needs a reviewed --action update")
        content = profile.current
        header = content.split(b"developer_instructions", 1)[0]
        intents = _SANDBOX.findall(header)
        if len(intents) != 1 or re.search(rb"(?m)^model(?:_reasoning_effort)?\s*=", header):
            raise PackError("specialist model binding or sandbox intent is unsafe")
        before = None if state == "missing" else historical.get(key, content)
        after = None if selection.action == "uninstall" else content
        operation = Operation(
            os.fspath(agents / _filename(key)), None if before is None else _sha256(before),
            None if after is None else _sha256(after), None,
        )
        operations.append(operation)
        if before != after:
            changes.append({
                "id": key, "destination": operation.path, "sandbox_mode": intents[0].decode("ascii"),
                "removes_mcp_settings": before is not None and b"[mcp_servers." in before,
                "removes_model_pins": before == profile.pinned,
                "before_sha256": operation.before_sha256, "after_sha256": operation.after_sha256,
                "before_content": None if before is None else before.decode("utf-8"),
                "proposed_content": None if after is None else after.decode("utf-8"),
                "mode": None if after is None else "0600",
            })
    review = {
        "schema_version": 1, "version": __version__, "action": selection.action, "tier": selection.tier,
        "manifest_sha256": _manifest_hashes(),
        "ids": selection.ids, "project": None if selection.project is None else os.fspath(selection.project),
        "project_identity": selection.project_identity, "signals": selection.signals,
        "destination": os.fspath(agents), "home_identity": home_identity, "agents_identity": root_identity,
        "upstream_commit": UPSTREAM_COMMIT, "upstream_repository": UPSTREAM_REPOSITORY,
        "license": verified_license().decode("utf-8"), "model_binding": "inherit", "changes": changes,
    }
    return review, (_observation(agents, root_identity), *operations)


def _review_bytes(document: Mapping[str, object]) -> bytes:
    content = (json.dumps(document, sort_keys=True, indent=2) + "\n").encode("utf-8")
    if len(content) > MAX_REVIEW_BYTES:
        raise PackError("specialist review exceeds the size limit")
    return content


def preview(
    state: Path, agents: Path, tier: str, *, action: str = "install",
    ids: Sequence[str] = (), groups: Sequence[str] = (), project: Optional[Path] = None,
    now: Optional[int] = None, summary: bool = False,
) -> CommandResult:
    """Prepare a review for this scope only. No-op previews create no state."""
    supported, reason = platform_mutation_supported()
    if tier != "essential" and not supported:
        raise SecurityError(reason)
    if supported:
        _check_roots(state, agents)
    available = {} if tier == "essential" else _ids(_render_versions())
    selection = _select(tier, action, available, ids, groups, project)
    data = {
        "phase": "preview", "tier": tier, "action": action, "ids": selection.ids,
        "signals": selection.signals, "destination": os.fspath(agents), "applied": False,
        "change_count": 0, "approval_required": False, "model_binding": "inherit",
    }
    if not selection.ids:
        if supported:
            _manifest_hashes()
        return command_result("activate", data=data)
    selected = {key: available[key] for key in selection.ids}
    review, operations = _snapshot(agents, selection, selected)
    if not review["changes"]:
        return command_result("activate", data=data)
    content = _review_bytes(review)
    ensure_private_directory(state)
    plans = _ensure_private_child(state, PLANS)
    reviews = _ensure_private_child(state, REVIEWS)
    path = reviews / (secrets.token_hex(16) + ".json")
    with _locked_roots((state, reviews)) as descriptors:
        state_identity = _identity_hash(os.fstat(descriptors[state]))
        create_private_file_at_locked(descriptors[reviews], path.name, content)
    # A fresh, unpredictable review name binds even identical same-second
    # previews to distinct approvals. Only the token hash is stored by plans.
    bound = (_observation(state, state_identity), _observation(path, _sha256(content)), *operations)
    token = create_plan(PLAN_KIND, bound, plans, now=now)
    plan = load_plan(token, PLAN_KIND, plans, now=now)
    changes = review["changes"]
    data.update(
        approval_required=True, token=token, approval_digest=approval_digest(plan),
        manifest_sha256=review["manifest_sha256"],
        review_path=os.fspath(path), review_sha256=_sha256(content), change_count=len(changes),
        removes_mcp_from=[item["id"] for item in changes if item["removes_mcp_settings"]],
        removes_model_pins_from=[item["id"] for item in changes if item["removes_model_pins"]],
        sandbox_counts={mode: sum(item["sandbox_mode"] == mode for item in changes)
                        for mode in ("read-only", "workspace-write")},
        expires_in_seconds=PLAN_TTL_SECONDS, expires_at=plan.expires_at, upstream_commit=UPSTREAM_COMMIT,
    )
    if not summary:
        data["changes"] = [{k: v for k, v in change.items() if k not in ("before_content", "proposed_content")}
                           for change in changes]
    return command_result("activate", data=data)


def _read_review(operation: Operation, state: Path):
    path = Path(operation.path)
    if (path.parent != state / REVIEWS or os.fspath(path) != operation.path
            or not _REVIEW_NAME.fullmatch(path.name)):
        raise PlanError("unexpected activation review path")
    content = _read_optional(path.parent, path.name, MAX_REVIEW_BYTES, required_mode=0o600)
    if content is None or operation != _observation(path, _sha256(content)):
        raise PackError("specialist review changed after preview")
    validate_json_nesting(content)
    try:
        review = parse_json_object(content.decode("utf-8"))
    except (ValueError, UnicodeError) as error:
        raise PackError("invalid specialist review") from error
    return content, review


def _publish(plan: MutationPlan, state: Path, agents: Path) -> CommandResult:
    if len(plan.operations) < 4 or len(plan.operations) > PACK_AGENT_COUNT + 3:
        raise PlanError("incomplete activation plan")
    descriptor = open_parent_directory_nofollow(state)
    try:
        if plan.operations[0] != _observation(state, _identity_hash(os.fstat(descriptor))):
            raise PackError("activation state root changed after preview")
    finally:
        os.close(descriptor)
    content, review = _read_review(plan.operations[1], state)
    available = _ids(_render_versions())
    tier, action, ids, project = (review.get(key) for key in ("tier", "action", "ids", "project"))
    if (tier not in TIERS[1:] or action not in ACTIONS or not isinstance(ids, list)
            or not all(isinstance(key, str) for key in ids)
            or project is not None and not isinstance(project, str)):
        raise PlanError("invalid activation review selection")
    selection = _select(tier, action, available, ids if tier == "custom" else (), (),
                        None if project is None else Path(project))
    selected = {key: available[key] for key in selection.ids}
    current, operations = _snapshot(agents, selection, selected)
    if current["manifest_sha256"] != review.get("manifest_sha256"):
        raise PackError("plugin manifests changed after preview. Review again")
    if (_review_bytes(current) != content or operations != plan.operations[2:] or not current["changes"]):
        raise PackError("specialist selection, source or destination changed after preview. Review again")
    identity = current["agents_identity"]
    if identity is None:
        # Create the leaf exclusively after approval. A new directory at this
        # location, even an empty one, invalidates the prior observation.
        descriptor = open_owned_directory_nofollow(agents.parent)
        try:
            if current["home_identity"] != _identity_hash(os.fstat(descriptor)):
                raise PackError("Codex home changed after preview")
            os.mkdir(agents.name, mode=0o700, dir_fd=descriptor)
            os.fsync(descriptor)
            identity = _identity_hash(os.stat(agents.name, dir_fd=descriptor, follow_symlinks=False))
        finally:
            os.close(descriptor)
    result = _publish_profiles(operations[1:], agents, {_filename(k): v for k, v in selected.items()},
                               action, root_identity=identity, manifest_hashes=current["manifest_sha256"])
    return command_result("activate", data={
        "phase": "apply", "tier": tier, "action": action, "ids": selection.ids,
        "destination": os.fspath(agents), "change_count": result.data["change_count"],
        "applied": True, "disk_verified": True, "host_loaded": "unknown",
        "fresh_session_required": True, "upstream_commit": UPSTREAM_COMMIT,
    })


def apply(state: Path, agents: Path, token: str, approval: str, now: Optional[int] = None) -> CommandResult:
    """Consume one explicit host approval, then revalidate the entire review."""
    _check_roots(state, agents)
    return consume_plan(token, PLAN_KIND, state / PLANS, lambda plan: _publish(plan, state, agents),
                        approval=approval, now=now)


def run(args: argparse.Namespace, state: Path, agents: Path) -> CommandResult:
    if os.environ.get("CODEX_HOME") == "":
        raise SecurityError("CODEX_HOME is empty. Set an explicit home or unset the override")
    if args.phase == "status":
        return status(state, agents, args.project)
    if args.phase == "preview":
        return preview(state, agents, args.tier, action=args.action, ids=args.ids,
                       groups=args.groups, project=args.project, summary=args.summary)
    if args.phase == "cancel":
        _check_roots(state, agents)
        discard_plan(args.token, PLAN_KIND, state / PLANS)
        return command_result("activate", data={"phase": "cancel", "cancelled": True, "applied": False})
    if args.phase == "apply":
        return apply(state, agents, args.token, args.approval)
    raise ValueError("unknown activation phase")
