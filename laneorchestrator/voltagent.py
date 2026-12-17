"""Pinned, attributed VoltAgent pack with safe one-time installation.

The upstream TOML profiles are bundled as a release asset.  They are never
executed while being inspected: this module verifies the exact source tree,
renders an allowlist of role fields, and installs the resulting
namespaced profiles through a short-lived approved plan.
"""

from __future__ import annotations

from contextlib import nullcontext
from dataclasses import dataclass
import hashlib
import os
import re
import stat
from pathlib import Path
from typing import Dict, Mapping, Optional, Sequence, Tuple

from . import __version__
from .diagnostics import CommandResult, command_result
from .plans import (
    MutationPlan, Operation, PlanError, approval_digest, consume_plan, create_plan,
    load_plan, validate_json_nesting,
)
from .profiles import _identity_hash, _observation
from .security import (
    SecurityError,
    close_private_lock,
    open_parent_directory_nofollow,
    open_private_lock_at,
    open_owned_directory_nofollow,
    open_owned_lock_at,
    parse_json_object,
    private_temporary_name,
    read_bundled_asset,
    read_directory_nofollow,
    read_regular_nofollow,
    validate_destination_at,
    write_all,
)


UPSTREAM_REPOSITORY = "https://github.com/VoltAgent/awesome-codex-subagents"
UPSTREAM_COMMIT = "5605c9c18b3687993919d6cc467af4a34898fee2"
UPSTREAM_LICENSE_SHA256 = "6d4bdc9a9cf30e7beb593475fdcdbf29f981ea6bd7923f202866145409f87b44"
UPSTREAM_TREE_SHA256 = "e80967711ac1b9153962ac1efd6fb57257b492d991ad0a3c1c1a4bccf851d56a"
PACK_AGENT_COUNT = 172
PACK_PREFIX = "laneorchestrator-voltagent-"
PACK_MODEL = "gpt-5.6-terra"
PACK_REASONING_EFFORT = "high"
PACK_PLAN_KIND = "voltagent.install"
PACK_PLANS_DIRECTORY = "voltagent-plans"
MAX_PACK_FILE_BYTES = 16 * 1024
MAX_MANIFEST_BYTES = 64 * 1024
_MANIFESTS = ("plugin.json", ".codex-plugin/plugin.json")

_HEADER = re.compile(
    r'name = "([a-z0-9][a-z0-9.-]{0,95})"\n'
    r'description = "([^"\\\x00-\x1f]{1,2048})"\n'
    r'model = "[a-z0-9.-]+"\nmodel_reasoning_effort = "[a-z]+"\n'
    r'sandbox_mode = "(read-only|workspace-write)"\n'
    r'developer_instructions = '
)
_PARENT_EXCEPTION = re.compile(
    r",? unless (?:explicitly )?(?:requested|asked)(?: by the parent agent)?(?=\.$)"
)
DEFENSIVE_PROFILES = frozenset((
    "ad-security-reviewer", "penetration-tester", "powershell-security-hardening",
    "security-auditor", "security-engineer",
))
_SAFE_DESCRIPTIONS = {
    "agent-installer": "Use for read-only planning of agent file selection, installation scope and safe rollback.",
    "browser-debugger": "Use for browser-based reproduction, UI evidence gathering or client-side debugging with authorised tools.",
    "penetration-tester": "Use for a defensive, read-only review of supplied application security evidence and remediation priorities.",
    "visual-asset-generator": "Use for read-only design briefs for icons, favicons, social images, logos and wordmarks.",
}
_PROFILE_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,127}\.toml$")


class PackError(SecurityError):
    """Raised when the attributed agent pack or its installation is unsafe."""


class _ProfileModeError(PackError):
    """An otherwise recognisable specialist no longer has its private mode."""


def _repository_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _source_root() -> Path:
    return _repository_root() / "agents" / "voltagent-upstream"


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _manifest_hashes() -> Mapping[str, str]:
    """Validate the local plugin pair and bind their exact bytes to the review.

    The directory ZIP has neither a marketplace nor the release-check scripts.
    Read only the two shipped manifests, relative to this installed package.
    """
    root = _repository_root()
    hashes = {}
    documents = []
    for relative in _MANIFESTS:
        path = root / relative
        try:
            if not stat.S_ISDIR(path.parent.lstat().st_mode):
                raise PackError("plugin manifest directory is unsafe")
            before = path.lstat()
            if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                    or before.st_mode & (stat.S_IWGRP | stat.S_IWOTH)):
                raise PackError("plugin manifest is unsafe")
            content = read_regular_nofollow(path, MAX_MANIFEST_BYTES)
            after = path.lstat()
            if (before.st_dev, before.st_ino, before.st_ctime_ns, before.st_mtime_ns) != (
                    after.st_dev, after.st_ino, after.st_ctime_ns, after.st_mtime_ns):
                raise PackError("plugin manifest changed while reading")
            validate_json_nesting(content)
            document = parse_json_object(content.decode("utf-8"))
        except PackError:
            raise
        except (OSError, ValueError) as error:
            raise PackError("plugin manifest is missing, unsafe or invalid") from error
        if document.get("name") != "laneorchestrator" or document.get("version") != __version__:
            raise PackError("plugin manifest identity or version does not match the installed package")
        hashes[relative] = _sha256(content)
        documents.append(document)
    public, codex = documents
    extensions = public.get("extensions")
    overlay = extensions.get("com.openai") if isinstance(extensions, dict) else None
    onboarding = "./skills/laneorchestrator-setup/SKILL.md"
    shared = {"name", "version", "description", "author", "homepage", "repository", "license", "keywords"}
    if (set(public) != shared | {"$schema", "extensions"}
            or public.get("$schema") != "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
            or not isinstance(overlay, dict) or set(extensions) != {"com.openai"}
            or set(overlay) != {"interface", "onboardingSkill", "requires_local_executor"}
            or overlay.get("requires_local_executor") is not True or overlay.get("onboardingSkill") != onboarding
            or not isinstance(overlay.get("interface"), dict)):
        raise PackError("plugin manifest does not describe the local onboarding skill")
    expected = {key: public[key] for key in shared}
    expected.update({"skills": "./skills/", "interface": overlay["interface"], "requires_local_executor": True,
                     "extensions": {"com.openai": {"onboardingSkill": onboarding}}})
    if codex != expected or codex.get("requires_local_executor") is not True:
        raise PackError("plugin manifests disagree about the installed plugin")
    return hashes


def _manifest_operations(hashes: Mapping[str, str]) -> Tuple[Operation, ...]:
    root = _repository_root()
    return tuple(_observation(root / relative, hashes[relative]) for relative in _MANIFESTS)


def _source_files() -> Tuple[Path, ...]:
    """Return the exact regular upstream agent files without following links."""

    root = _source_root()
    try:
        root_info = root.lstat()
    except OSError as error:
        raise PackError("bundled VoltAgent source is unavailable") from error
    if stat.S_ISLNK(root_info.st_mode) or not stat.S_ISDIR(root_info.st_mode):
        raise PackError("bundled VoltAgent source root is unsafe")
    pending = [root / "profiles"]
    files = []
    while pending:
        directory = pending.pop()
        try:
            info = directory.lstat()
            if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
                raise PackError("bundled VoltAgent source contains an unsafe directory")
            # On portable hosts a junction can look like a regular directory.
            # Check the whole chain before enumerating its contents.
            checked = nullcontext(directory) if hasattr(os, "O_NOFOLLOW") else read_directory_nofollow(directory)
            with checked as parent, os.scandir(parent) as entries:
                listed = sorted(entries, key=lambda entry: entry.name)
        except PackError:
            raise
        except (OSError, SecurityError) as error:
            raise PackError("bundled VoltAgent source cannot be traversed") from error
        for entry in reversed(listed):
            path = Path(entry.path)
            try:
                info = path.lstat()
            except OSError as error:
                raise PackError("bundled VoltAgent source cannot be inspected") from error
            if (stat.S_ISLNK(info.st_mode)
                    or getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)):
                raise PackError("bundled VoltAgent source contains a symbolic link")
            if stat.S_ISDIR(info.st_mode):
                pending.append(path)
            elif stat.S_ISREG(info.st_mode):
                if path.name == "README.md":
                    continue
                if path.suffix != ".toml":
                    raise PackError("bundled VoltAgent source contains an unexpected file")
                files.append(path)
            else:
                raise PackError("bundled VoltAgent source contains a non-regular file")
    ordered = tuple(sorted(files, key=lambda path: path.relative_to(root).as_posix()))
    if len(ordered) != PACK_AGENT_COUNT:
        raise PackError("bundled VoltAgent agent count does not match the pinned source")
    return ordered


def verified_license() -> bytes:
    """Return only the pinned licence for inclusion in a local review."""

    root = _source_root()
    try:
        for directory in (root.parent, root):
            if not stat.S_ISDIR(directory.lstat().st_mode):
                raise PackError("bundled VoltAgent source directory is unsafe")
        license_bytes = read_bundled_asset(root / "LICENSE", MAX_PACK_FILE_BYTES)
    except PackError:
        raise
    except (OSError, SecurityError) as error:
        raise PackError("bundled VoltAgent license is unavailable") from error
    if _sha256(license_bytes) != UPSTREAM_LICENSE_SHA256:
        raise PackError("bundled VoltAgent license does not match the pinned source")
    return license_bytes


def _verified_source() -> Mapping[Path, bytes]:
    root = _source_root()
    verified_license()
    records = []
    contents: Dict[Path, bytes] = {}
    for path in _source_files():
        try:
            content = read_bundled_asset(path, MAX_PACK_FILE_BYTES)
        except (OSError, SecurityError) as error:
            raise PackError("bundled VoltAgent profile cannot be read safely") from error
        relative = path.relative_to(root).as_posix()
        records.append(relative.encode("utf-8") + b"\0" + _sha256(content).encode("ascii") + b"\n")
        contents[path] = content
    if _sha256(b"".join(records)) != UPSTREAM_TREE_SHA256:
        raise PackError("bundled VoltAgent profiles do not match the pinned source")
    return contents


@dataclass(frozen=True)
class _ProfileVersions:
    """Only current bytes can be installed. Old bytes identify prior releases."""

    current: bytes
    neutral: bytes
    pinned: bytes

    def matching_bytes(self, digest: Optional[str]) -> Optional[bytes]:
        if digest is not None:
            for content in (self.current, self.neutral, self.pinned):
                if digest == _sha256(content):
                    return content
        return None


def _safe_instructions(name: str, instructions: str, sandbox: str) -> str:
    # Keep the specialist advice. An upstream exception cannot let another
    # agent waive accuracy, user consent, or review and safety requirements.
    instructions = _PARENT_EXCEPTION.sub("", instructions)
    instructions = instructions.replace("explicit guardrails and parent-agent approval",
                                        "explicit guardrails and user approval")
    boundary = (
        "Stay within the assignment and host permissions. Inherit the selected model and reasoning effort. "
        "This role grants no authority to delegate, install tools, contact services or waive required review."
    )
    if sandbox == "read-only":
        boundary += " Read only. Recommend changes without applying them."
        instructions = instructions.replace("3. Implement or recommend ", "3. Recommend ")
        instructions = instructions.replace("- avoid speculative fixes unless explicitly requested",
                                            "- avoid speculative fixes")
    if name == "codebase-orchestrator":
        instructions = instructions.replace(
            "Operate strictly as analyze, propose, wait, execute. Never edit without explicit human approval, "
            "and always show before/after diffs for any change you would make.",
            "Analyse the scope, show proposed diffs and stop for the coordinator. Do not edit files.",
        )
    if name in DEFENSIVE_PROFILES:
        if sandbox != "read-only":
            raise PackError("security specialists must be read-only")
        boundary += (
            " Defensive review only. Use authorised evidence to recommend protective controls and recovery. "
            "Do not probe targets, test credentials, develop exploits or provide offensive instructions."
        )
    if name == "penetration-tester":
        instructions = (
            "Review the supplied design, existing test results and documented controls. "
            "Describe potential impacts, identify gaps in the evidence and prioritise remediation. "
            "Suggest safe regression checks for maintainers. Do not conduct a live assessment."
        )
    elif name == "visual-asset-generator":
        instructions = (
            "Review supplied branding and recommend image dimensions, contrast, composition and export formats. "
            "Return a design brief. Do not install packages, call generators, send data or write files."
        )
    return boundary + "\n\n" + instructions


def _render_one(content: bytes) -> Tuple[str, _ProfileVersions]:
    """Construct four permitted TOML keys from the exact pinned source format."""
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError as error:
        raise PackError("bundled VoltAgent profile is not UTF-8") from error
    # Support the fixed, audited source grammar on Python 3.9 and newer.
    # Never splice an upstream table, preamble or arbitrary TOML tail into
    # a deployable profile, even when a future pin contains extra settings.
    pieces = text.split('"""')
    if len(pieces) != 3:
        raise PackError("bundled VoltAgent instructions are ambiguous")
    header, body, tail = pieces
    match = _HEADER.fullmatch(header)
    if (match is None or not body.startswith("\n") or not body.endswith("\n")
            or "\\" in body or any(ord(c) < 32 and c not in "\n\t" for c in body)):
        raise PackError("bundled VoltAgent profile has an invalid header or body")
    identifier, description, sandbox = match.groups()
    if tail.strip() and identifier not in ("browser-debugger", "docs-researcher"):
        raise PackError("unexpected settings after VoltAgent instructions")
    filename = PACK_PREFIX + identifier.replace(".", "-") + ".toml"
    if _PROFILE_RE.fullmatch(filename) is None:
        raise PackError("bundled VoltAgent profile name is unsafe")
    marker = "# managed-by: laneorchestrator voltagent {0}\n".format(UPSTREAM_COMMIT)
    identity = 'name = "{0}"\n'.format(filename[:-5])
    bindings = "# model-binding: per-task-v2\n# thinking-binding: per-task-v2\n"
    mode = 'sandbox_mode = "{0}"\n'.format(sandbox)
    opening = 'developer_instructions = """'
    previous_header = marker + identity + 'description = "' + description + '"\n' + bindings + mode
    neutral = (previous_header + opening + body + '"""' + tail).encode("utf-8")
    pinned = neutral.replace(b"# model-binding: per-task-v2", b'model = "gpt-5.6-terra"', 1).replace(
        b"# thinking-binding: per-task-v2", b'model_reasoning_effort = "high"', 1)
    description = _SAFE_DESCRIPTIONS.get(identifier, description)
    guidance = _safe_instructions(identifier, body[1:-1], sandbox)
    profile = (marker + identity + 'description = "' + description + '"\n' + bindings + mode
               + opening + "\n" + guidance + '\n"""\n').encode("utf-8")
    if len(profile) > MAX_PACK_FILE_BYTES:
        raise PackError("rendered specialist exceeds the profile size limit")
    return filename, _ProfileVersions(profile, neutral, pinned)


def _render_versions() -> Mapping[str, _ProfileVersions]:
    """Verify and render the pinned source once for one lifecycle operation."""
    rendered: Dict[str, _ProfileVersions] = {}
    for path, content in _verified_source().items():
        name, profile = _render_one(content)
        if name != PACK_PREFIX + path.stem.replace(".", "-") + ".toml" or name in rendered:
            raise PackError("bundled VoltAgent profiles have a mismatched or duplicate name")
        rendered[name] = profile
    if len(rendered) != PACK_AGENT_COUNT:
        raise PackError("bundled VoltAgent rendering is incomplete")
    return dict(sorted(rendered.items()))


def render_pack() -> Mapping[str, bytes]:
    """Return only installable, model-neutral profiles without tool configuration."""
    return {name: profile.current for name, profile in _render_versions().items()}


def legacy_pack() -> Mapping[str, bytes]:
    """Reconstruct the previous pinned Terra/high bytes for migration tests."""
    return {name: profile.pinned for name, profile in _render_versions().items()}


def _plan_kind(action: str) -> str:
    if action not in ("install", "update", "uninstall"):
        raise PackError("unsupported specialist lifecycle action")
    return "voltagent." + action


def pack_inventory() -> CommandResult:
    """Return the pinned source identity without mutating user state."""

    profiles = render_pack()
    return command_result(
        "voltagent",
        data={
            "agent_count": len(profiles),
            "model": None,
            "reasoning_effort": None,
            "model_binding": "per-task-v2",
            "upstream_commit": UPSTREAM_COMMIT,
            "upstream_repository": UPSTREAM_REPOSITORY,
        },
    )


def _plans_root(state_root: Path) -> Path:
    """Create or validate the exact private plan child without following links."""

    state = Path(state_root)
    parent_fd = lock_fd = -1
    try:
        parent_fd = open_parent_directory_nofollow(state)
        lock_fd = open_private_lock_at(parent_fd)
        try:
            metadata = os.stat(PACK_PLANS_DIRECTORY, dir_fd=parent_fd, follow_symlinks=False)
        except FileNotFoundError:
            os.mkdir(PACK_PLANS_DIRECTORY, mode=0o700, dir_fd=parent_fd)
            os.fsync(parent_fd)
            metadata = os.stat(PACK_PLANS_DIRECTORY, dir_fd=parent_fd, follow_symlinks=False)
        if (
            stat.S_ISLNK(metadata.st_mode)
            or not stat.S_ISDIR(metadata.st_mode)
            or metadata.st_uid != os.geteuid()
            or stat.S_IMODE(metadata.st_mode) != 0o700
        ):
            raise PackError("private VoltAgent plan state is unsafe")
    except OSError as error:
        raise PackError("could not create private VoltAgent plan state") from error
    except SecurityError as error:
        raise PackError("private VoltAgent plan state is unsafe") from error
    finally:
        if lock_fd >= 0:
            close_private_lock(lock_fd)
        if parent_fd >= 0:
            os.close(parent_fd)
    return state / PACK_PLANS_DIRECTORY


def _destination_hashes(
    root: Path, names: Sequence[str],
) -> Tuple[Mapping[str, Optional[str]], Tuple[str, ...]]:
    """Read a bounded set through one validated directory, including legacy setup."""
    try:
        root.lstat()
    except FileNotFoundError:
        return {name: None for name in names}, ()
    except OSError as error:
        raise PackError("could not inspect VoltAgent destination") from error
    descriptor = -1
    try:
        descriptor = open_owned_directory_nofollow(root)
        observed = {}
        unsafe_modes = []
        for name in names:
            try:
                observed[name] = _destination_hash_at(descriptor, name)
            except _ProfileModeError:
                unsafe_modes.append(name)
        return observed, tuple(unsafe_modes)
    except (OSError, SecurityError) as error:
        raise PackError("could not read VoltAgent destination safely") from error
    finally:
        if descriptor >= 0:
            os.close(descriptor)


def pack_status(agents_root: Path) -> CommandResult:
    """Report whether all bundled specialist profiles are present and exact."""

    rendered = _render_versions()
    root = Path(agents_root)
    installed = missing = legacy = 0
    observed_hashes, unsafe_modes = _destination_hashes(root, tuple(rendered))
    drifted = len(unsafe_modes)
    for name, observed in observed_hashes.items():
        expected = rendered[name]
        if observed is None:
            missing += 1
        elif observed == _sha256(expected.current):
            installed += 1
        elif expected.matching_bytes(observed) is not None:
            legacy += 1
        else:
            drifted += 1
    return command_result(
        "voltagent",
        data={"agent_count": len(rendered), "installed": installed, "missing": missing, "drifted": drifted, "legacy": legacy},
    )


def preview_install(agents_root: Path, state_root: Path, now: Optional[int] = None, action: str = "install") -> Tuple[str, CommandResult]:
    """Create an exact, short-lived plan for installing the entire agent pack."""

    rendered = _render_versions()
    root = Path(agents_root)
    if not root.is_absolute() or not Path(state_root).is_absolute():
        raise PackError("VoltAgent roots must be absolute")
    manifests = _manifest_hashes()
    observed, unsafe_modes = _destination_hashes(root, tuple(rendered))
    if unsafe_modes:
        raise PackError("VoltAgent profile mode must be 0600. Inspect " + unsafe_modes[0])
    present = {name: digest for name, digest in observed.items() if digest is not None}
    expected = {name: _sha256(profile.current) for name, profile in rendered.items()}
    kind = _plan_kind(action)
    if action == "install":
        if present and set(present) != set(rendered):
            raise PackError("partial VoltAgent installation is refused; use update to recover known managed profiles")
        if any(present[name] != expected[name] for name in present):
            raise PackError("VoltAgent profile collision or drift is refused; use update for the exact legacy pack")
    elif any(rendered[name].matching_bytes(present[name]) is None for name in present):
        raise PackError("VoltAgent lifecycle refuses user edits or unknown profile content")
    if action == "uninstall":
        expected = {name: None for name in rendered}
    operations = _manifest_operations(manifests) + tuple(
        Operation(
            path=os.fspath(root / name),
            before_sha256=observed[name],
            after_sha256=expected[name],
            content_b64=None,
        )
        for name in rendered
    )
    plans_root = _plans_root(Path(state_root))
    try:
        token = create_plan(kind, operations, plans_root, now=now)
        plan = load_plan(token, kind, plans_root, now=now)
    except PlanError as error:
        raise PackError("could not create VoltAgent installation plan") from error
    return token, command_result(
        "voltagent",
        data={
            "action": action,
            "agent_count": len(rendered),
            "approval_digest": approval_digest(plan),
            "change_count": sum(observed[name] != expected[name] for name in rendered),
            "expires_in_seconds": 600,
            "phase": "preview",
            "token": token,
            "upstream_commit": UPSTREAM_COMMIT,
            "manifest_sha256": manifests,
            "changes": [
                {"destination": os.fspath(root / name), "proposed_content": None if action == "uninstall" else profile.current.decode("utf-8"), "mode": "0600"}
                for name, profile in rendered.items() if observed[name] != expected[name]
            ],
        },
    )


def _validate_plan(
    operations: Sequence[Operation], agents_root: Path,
    rendered: Mapping[str, _ProfileVersions], action: str = "install",
) -> None:
    _plan_kind(action)
    expected = {os.fspath(agents_root / name): profile for name, profile in rendered.items()}
    if not expected or len(operations) != len(expected):
        raise PackError("VoltAgent plan is incomplete")
    for operation in operations:
        profile = expected.pop(operation.path, None)
        if profile is None or operation.content_b64 is not None:
            raise PackError("VoltAgent plan contains a duplicate or unexpected destination")
        intended = None if action == "uninstall" else _sha256(profile.current)
        if operation.after_sha256 != intended:
            raise PackError("VoltAgent plan does not match the pinned pack")
        if operation.before_sha256 is not None:
            prior = profile.matching_bytes(operation.before_sha256)
            if prior is None or (action == "install" and prior != profile.current):
                raise PackError("VoltAgent plan has an invalid destination state")


def _write_temporary(parent_fd: int, final_name: str, content: bytes) -> str:
    temporary = private_temporary_name(final_name)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    descriptor = -1
    staged = False
    try:
        descriptor = os.open(temporary, flags, 0o600, dir_fd=parent_fd)
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.geteuid():
            raise PackError("VoltAgent temporary file is unsafe")
        os.fchmod(descriptor, 0o600)
        write_all(descriptor, content)
        os.fsync(descriptor)
        staged = True
        return temporary
    except OSError as error:
        raise PackError("could not stage VoltAgent profile safely") from error
    finally:
        if descriptor >= 0:
            os.close(descriptor)
            if not staged:
                _unlink_if_present(parent_fd, temporary)


def _unlink_if_present(parent_fd: int, name: str) -> None:
    try:
        info = validate_destination_at(parent_fd, name)
        if info is not None:
            os.unlink(name, dir_fd=parent_fd)
    except OSError as error:
        raise PackError("could not roll back VoltAgent installation") from error


def _destination_hash_at(parent_fd: int, name: str) -> Optional[str]:
    """Only a private, stable, bounded profile can match a managed hash."""

    before = validate_destination_at(parent_fd, name)
    if before is None:
        return None
    if stat.S_IMODE(before.st_mode) != 0o600:
        raise _ProfileModeError("specialist mode must be 0600")
    flags = os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0)
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    descriptor = -1
    try:
        descriptor = os.open(name, flags, dir_fd=parent_fd)
        opened = os.fstat(descriptor)
        if (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino):
            raise PackError("VoltAgent destination changed while opening")
        if stat.S_IMODE(opened.st_mode) != 0o600:
            raise _ProfileModeError("specialist mode changed while opening")
        content = bytearray()
        while len(content) <= MAX_PACK_FILE_BYTES:
            chunk = os.read(
                descriptor, min(64 * 1024, MAX_PACK_FILE_BYTES + 1 - len(content))
            )
            if not chunk:
                break
            content.extend(chunk)
        if len(content) > MAX_PACK_FILE_BYTES:
            raise PackError("VoltAgent destination exceeds maximum size")
        after = validate_destination_at(parent_fd, name)
        if after is None or (after.st_dev, after.st_ino) != (opened.st_dev, opened.st_ino):
            raise PackError("VoltAgent destination changed while reading")
        if stat.S_IMODE(after.st_mode) != 0o600:
            raise _ProfileModeError("specialist mode changed while reading")
        return _sha256(bytes(content))
    except OSError as error:
        raise PackError("could not read VoltAgent destination safely") from error
    finally:
        if descriptor >= 0:
            os.close(descriptor)


def _apply_install(plan: MutationPlan, agents_root: Path, action: str = "install") -> CommandResult:
    manifests = _manifest_hashes()
    observations = _manifest_operations(manifests)
    if plan.operations[:len(observations)] != observations:
        raise PackError("plugin manifests changed after preview. Review again")
    return _publish_profiles(plan.operations[len(observations):], agents_root, _render_versions(), action,
                             manifest_hashes=manifests)


def _publish_profiles(
    planned: Sequence[Operation],
    agents_root: Path,
    rendered: Mapping[str, _ProfileVersions],
    action: str,
    *,
    manifest_hashes: Mapping[str, str],
    root_identity: Optional[str] = None,
) -> CommandResult:
    """Publish an exact selection from a verified rendering under the shared lock."""
    root = Path(agents_root)
    _validate_plan(planned, root, rendered, action)
    operations = {Path(item.path).name: item for item in planned}
    directory_fd = lock_fd = -1
    staged: Dict[str, str] = {}
    previous: Dict[str, Optional[bytes]] = {}
    published = []
    try:
        directory_fd = open_owned_directory_nofollow(root)
        lock_fd = open_owned_lock_at(directory_fd)
        if root_identity is not None and _identity_hash(os.fstat(directory_fd)) != root_identity:
            raise PackError("specialist destination changed after preview")
        for name, profile in rendered.items():
            operation = operations[name]
            digest = _destination_hash_at(directory_fd, name)
            if digest != operation.before_sha256:
                raise PackError("VoltAgent state changed after preview")
            if operation.before_sha256 == operation.after_sha256:
                continue
            previous[name] = profile.matching_bytes(digest)
            if action != "uninstall":
                staged[name] = _write_temporary(directory_fd, name, profile.current)
        if _manifest_hashes() != manifest_hashes:
            raise PackError("plugin manifests changed while staging. Review again")
        for name in previous:
            observed = _destination_hash_at(directory_fd, name)
            if observed != operations[name].before_sha256:
                raise PackError("specialist destination changed while staging")
            published.append(name)
            if action == "uninstall":
                os.unlink(name, dir_fd=directory_fd)
            else:
                os.replace(staged[name], name, src_dir_fd=directory_fd, dst_dir_fd=directory_fd)
        os.fsync(directory_fd)
        for name in rendered:
            observed = _destination_hash_at(directory_fd, name)
            if observed != operations[name].after_sha256:
                raise PackError("specialist verification failed after publication")
    except (OSError, SecurityError, KeyboardInterrupt) as error:
        rollback_errors = []
        for name in reversed(published):
            try:
                prior = previous[name]
                observed = _destination_hash_at(directory_fd, name)
                if observed == operations[name].before_sha256:
                    continue
                if observed != operations[name].after_sha256:
                    # Never erase a third party's new contents while unwinding.
                    raise PackError("specialist changed during rollback")
                if prior is None:
                    _unlink_if_present(directory_fd, name)
                else:
                    temporary = _write_temporary(directory_fd, name, prior)
                    try:
                        os.replace(temporary, name, src_dir_fd=directory_fd, dst_dir_fd=directory_fd)
                    finally:
                        _unlink_if_present(directory_fd, temporary)
            except (OSError, SecurityError) as rollback_error:
                rollback_errors.append(str(rollback_error))
        for temporary in staged.values():
            try:
                _unlink_if_present(directory_fd, temporary)
            except (OSError, SecurityError) as rollback_error:
                rollback_errors.append(str(rollback_error))
        if directory_fd >= 0:
            try:
                os.fsync(directory_fd)
            except OSError:
                rollback_errors.append("directory sync failed")
        if rollback_errors:
            raise PackError("VoltAgent lifecycle rollback was incomplete; inspect status before recovery") from error
        if isinstance(error, PackError):
            raise
        if isinstance(error, KeyboardInterrupt):
            raise PackError("specialist publication interrupted and rolled back") from error
        raise PackError("VoltAgent lifecycle failed safely") from error
    finally:
        if lock_fd >= 0:
            close_private_lock(lock_fd)
        if directory_fd >= 0:
            os.close(directory_fd)
    return command_result("voltagent", data={"action": action, "agent_count": len(rendered),
        "change_count": len(previous), "phase": "apply", "upstream_commit": UPSTREAM_COMMIT})


def apply_install(token: str, agents_root: Path, state_root: Path, approval: Optional[str] = None, now: Optional[int] = None, action: str = "install") -> CommandResult:
    """Consume exactly one approved plan and install all pinned specialists."""

    plans_root = _plans_root(Path(state_root))
    try:
        return consume_plan(token, _plan_kind(action), plans_root, lambda plan: _apply_install(plan, Path(agents_root), action), approval=approval, now=now)
    except PackError:
        raise
    except PlanError as error:
        # Keep the public PackError boundary while preserving the bounded plan
        # lifecycle message so the CLI can map precise stable PLAN_* codes.
        raise PackError(str(error)) from error
    except SecurityError as error:
        raise PackError("VoltAgent installation plan could not be applied") from error
