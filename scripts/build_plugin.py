#!/usr/bin/env python3
"""Build the skills-only directory ZIP separately from the source release."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

if __package__ in (None, ""):
    sys.path.insert(0, os.fspath(Path(__file__).resolve().parents[1]))

from scripts.build_release import (
    _release_root,
    _safe_output,
    _write_exclusive,
    release_version,
)
from scripts.plugin_contents import MAX_BYTES, PluginError, plugin_members


@dataclass(frozen=True)
class PluginBuild:
    zip_path: Path
    sums_path: Path
    sha256: str


def zip_bytes(members: Mapping[str, bytes]) -> bytes:
    """STORE avoids differences across compression libraries and Python versions."""
    target = io.BytesIO()
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_STORED, allowZip64=False) as archive:
        for name in sorted(members):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, members[name])
    if target.tell() > MAX_BYTES:
        raise PluginError("plugin ZIP exceeds the directory package budget")
    return target.getvalue()


def artifact_name(version: str) -> str:
    return f"laneorchestrator-{version}-plugin.zip"


def checksum(name: str, data: bytes) -> bytes:
    return f"{hashlib.sha256(data).hexdigest()}  {name}\n".encode("ascii")


def build_plugin(root: Path, output: Path) -> PluginBuild:
    """Write only a versioned directory ZIP and its own SHA256SUMS."""
    root = _release_root(root)
    members = plugin_members(root)
    version = release_version(root)
    if json.loads(members["plugin.json"])["version"] != version:
        raise PluginError("package identity changed during build")
    data = zip_bytes(members)
    destination = _safe_output(root, Path(output))
    archive = destination / artifact_name(version)
    sums = destination / "SHA256SUMS"
    _write_exclusive(archive, data)
    try:
        _write_exclusive(sums, checksum(archive.name, data))
    except Exception:
        archive.unlink()
        raise
    return PluginBuild(archive, sums, hashlib.sha256(data).hexdigest())


def main(argv: Sequence[str] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="empty directory outside the source tree")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    try:
        plugin = build_plugin(args.root, args.output)
    except (OSError, ValueError) as error:
        print(f"build_plugin: {error}", file=sys.stderr)
        return 1
    print(plugin.sums_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
