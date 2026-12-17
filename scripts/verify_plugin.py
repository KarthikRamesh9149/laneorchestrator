#!/usr/bin/env python3
"""Verify a directory ZIP against this trusted checkout and smoke-test the extraction.

Never interpret an untrusted ZIP directory or execute code on the strength of a
supplied checksum alone. The entire bounded file, including both sets of headers,
must first equal the deterministic representation of the reviewed source.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from itertools import islice
from pathlib import Path
from typing import Mapping, Sequence

TRUSTED_ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, os.fspath(TRUSTED_ROOT))

from scripts.build_plugin import artifact_name, checksum, zip_bytes
from scripts.build_release import _release_root, release_version
from scripts.check_manifests import read_component
from scripts.plugin_contents import MAX_BYTES, MODULES, PluginError, plugin_members


def _extract(data: bytes, members: Mapping[str, bytes], destination: Path) -> None:
    """Materialise only previously checked file names, never ZIP-supplied paths."""
    with zipfile.ZipFile(io.BytesIO(data), "r") as archive:
        if archive.namelist() != sorted(members):
            raise PluginError("unexpected directory ZIP contents")
        for name, expected in members.items():
            info = archive.getinfo(name)
            if (
                info.compress_type != zipfile.ZIP_STORED or info.file_size != len(expected)
                or info.external_attr != 0o100644 << 16 or info.flag_bits or info.extra
            ):
                raise PluginError("unsafe directory ZIP metadata")
            body = archive.read(info)
            if body != expected:
                raise PluginError("directory ZIP member differs from reviewed source")
            target = destination / name
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with target.open("xb") as output:
                output.write(body)


def _smoke(plugin: Path, version: str) -> None:
    """Run the exact installed entry points outside the checkout without user state."""
    home, project = plugin.parent / "home", plugin.parent / "unrelated project"
    codex = home / ".codex"
    codex.mkdir(mode=0o700, parents=True)
    project.mkdir(mode=0o700)
    env = {"HOME": str(home), "CODEX_HOME": str(codex), "PATH": "", "TMPDIR": str(plugin.parent)}

    def run(*args: str, codes: tuple = (0,)) -> str:
        result = subprocess.run(
            [sys.executable, "-ISB", *args], cwd=project, env=env, stdin=subprocess.DEVNULL,
            capture_output=True, encoding="utf-8", timeout=30, check=False,
        )
        if result.returncode not in codes or result.stderr:
            raise PluginError(f"extracted plugin check failed ({Path(args[0]).name})")
        return result.stdout

    # Omit site packages and the caller's working directory from module lookup.
    run("-c", "import importlib,sys\nsys.path.insert(0,sys.argv[1])\n"
        "for name in sys.argv[2:]: importlib.import_module('laneorchestrator.'+name)",
        str(plugin), *MODULES)
    onboard = str(plugin / "skills/laneorchestrator-setup/scripts/onboard.py")
    primary = str(plugin / "skills/laneorchestrator/scripts/orchestrate.py")
    versions = json.loads(run(onboard, "version", "--json"))["data"]
    if any(versions.get(field) != version for field in ("package_version", "manifest_version", "version")):
        raise PluginError("extracted version mismatch")
    # An empty home intentionally has no installed profiles, Codex CLI or entitlement.
    doctor = json.loads(run(onboard, "doctor", "--json", codes=(0, 1)))
    levels = {item["code"]: item["level"] for item in doctor["diagnostics"]}
    if any(levels.get(code) != "PASS" for code in ("PLUGIN_MANIFEST", "BUNDLED_PROFILES", "CAPABILITY_DISCOVERY")):
        raise PluginError("extracted manifest, profile or discovery diagnostic failed")
    state = json.loads(run(onboard, "activate", "status", "--project", str(project), "--json"))["data"]
    if (
        state.get("phase") != "status" or state.get("agent_count") != 172
        or state.get("installed") != 0 or state.get("missing") != 172
        or state.get("host_loaded") != "unknown" or state.get("model_binding") != "inherit"
    ):
        raise PluginError("unexpected fresh onboarding state")
    essential = json.loads(run(onboard, "activate", "preview", "--tier", "essential", "--json"))["data"]
    if (
        essential.get("applied") is not False or essential.get("approval_required") is not False
        or essential.get("change_count") != 0
    ):
        raise PluginError("essential setup proposed profile changes")
    compact = json.loads(run(onboard, "check", "--json"))["data"]
    if (compact.get("version") != versions["package_version"] or compact.get("changes") != 0
            or compact.get("specialists", {}).get("available") != 172
            or compact.get("specialists", {}).get("installed") != 0
            or compact.get("example", {}).get("path") != "investigate"):
        raise PluginError("unexpected Essential check")
    example = json.loads(run(onboard, "first-task"))["data"]["summary"]
    if example.get("path") != "investigate" or "no edits" not in example.get("checks", []):
        raise PluginError("onboarding example is not read-only")
    card = json.loads(run(
        primary, "--objective", "Fix a heading", "--known-area", "--acceptance-criteria",
        "--files", "1", "--risk-assessment", "low", "--json",
    ))["data"]["route_card"]
    if (
        card["schema_version"] != 3 or card["execution"]["path"] != "direct"
        or card["execution"]["runtime_observed"] is not False or card["assignments"] != []
    ):
        raise PluginError("unexpected extracted first route")
    interface = json.loads((plugin / "plugin.json").read_bytes())["extensions"]["com.openai"]["interface"]
    _, migration, parallel = interface["defaultPrompt"]
    for text, future in ((migration, True), (parallel, False)):
        probe = json.loads(run(
            primary, "--objective", text, "--known-area", "--acceptance-criteria",
            "--files", "2", "--risk-assessment", "normal", "--brief", "--require-direct", "--json",
            codes=(1,),
        ))["data"]["summary"]
        if probe["path"] != "investigate" or "no edits" not in probe["checks"] or probe["future_review"] is not future:
            raise PluginError("planning starter did not preserve read-only scope and future review")
    if list(home.iterdir()) != [codex] or any(codex.iterdir()) or any(project.iterdir()):
        raise PluginError("read-only startup modified the home or workspace")


def verify_plugin(directory: Path, *, root: Path = TRUSTED_ROOT) -> str:
    """Return the verified digest after checking both artifacts and extracted behavior."""
    root = _release_root(root)
    directory = _release_root(directory)
    members = plugin_members(root)
    version = release_version(root)
    name = artifact_name(version)
    with os.scandir(directory) as entries:
        names = {entry.name for entry in islice(entries, 3)}
    # The tagged release uses a distinct basename beside the source checksums.
    sums = "plugin-SHA256SUMS" if "plugin-SHA256SUMS" in names else "SHA256SUMS"
    if names != {name, sums}:
        raise PluginError("expected exactly one plugin ZIP and one checksum file")
    data = read_component(directory, name, MAX_BYTES)
    if read_component(directory, sums, 512) != checksum(name, data):
        raise PluginError("incorrect or malformed plugin SHA256SUMS")
    # Canonical comparison also rejects duplicate names, aliases, links, nested
    # roots, appended bytes, bombs, ZIP64, and divergent central/local headers.
    if data != zip_bytes(members):
        raise PluginError("ZIP differs from the canonical plugin built from the trusted source")
    if root != TRUSTED_ROOT:
        for key, body in members.items():
            if key.endswith(".py") and body != read_component(TRUSTED_ROOT, key):
                raise PluginError("refusing to run code different from the verifier checkout")
    with tempfile.TemporaryDirectory(prefix="laneorchestrator-verify-") as temporary:
        plugin = Path(temporary).resolve() / "plugin"
        plugin.mkdir(mode=0o700)
        _extract(data, members, plugin)
        if plugin_members(plugin, packaged=True) != members:
            raise PluginError("extracted plugin does not match its source")
        _smoke(plugin, version)
        found = {item.relative_to(plugin).as_posix() for item in plugin.rglob("*") if not item.is_dir()}
        if found != set(members) or any(read_component(plugin, key, MAX_BYTES) != body for key, body in members.items()):
            raise PluginError("startup modified the extracted plugin")
    return hashlib.sha256(data).hexdigest()


def main(argv: Sequence[str] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--root", type=Path, default=TRUSTED_ROOT, help="source snapshot with identical runtime code")
    args = parser.parse_args(argv)
    try:
        digest = verify_plugin(args.directory, root=args.root)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError, zipfile.BadZipFile) as error:
        print(f"verify_plugin: {error}", file=sys.stderr)
        return 1
    print(f"Verified plugin bytes, extracted contents and isolated startup (SHA-256 {digest})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
