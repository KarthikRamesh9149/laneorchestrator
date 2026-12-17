"""Regression coverage for the public directory package, not the source ZIP."""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import unittest
import warnings
import zipfile
import zlib
from pathlib import Path
from unittest import mock

from scripts.build_plugin import build_plugin, zip_bytes
from scripts.check_manifests import _check_identity, check_manifests, check_png
from scripts.plugin_contents import (
    FILES,
    MAX_BYTES,
    SKILL_FILES,
    UPSTREAM,
    PluginError,
    _check_imports,
    _check_skill,
    plugin_members,
)
from scripts.verify_plugin import _extract, verify_plugin

ROOT = Path(__file__).resolve().parents[1]
ZIP_NAME = "laneorchestrator-0.6.0-plugin.zip"


def _manifests() -> tuple:
    return tuple(json.loads((ROOT / name).read_bytes()) for name in ("plugin.json", ".codex-plugin/plugin.json"))


class DirectoryMetadataTests(unittest.TestCase):
    def test_tighter_directory_listing_limits_apply_even_when_overlay_matches(self) -> None:
        self.assertEqual(check_manifests(ROOT), [])
        for field, value in (
            ("displayName", "A" * 31), ("shortDescription", "a" * 31),
            ("shortDescription", "One\nline"), ("longDescription", "a" * 4001),
            ("developerName", "a" * 81), ("category", "Other"),
            ("defaultPrompt", ["Use $laneorchestrator now"] * 4),
            ("defaultPrompt", ["Use $laneorchestrator with @server"]),
            ("defaultPrompt", ["Use $laneorchestrator " + "x" * 110]),
            ("defaultPrompt", ["Use $laneorchestrator now", "Use  $laneorchestrator  ｎｏｗ"]),
            ("defaultPrompt", ["Use $laneorchestrator now\u200b"]),
            ("capabilities", [f"item {i}" for i in range(21)]), ("capabilities", ["A" * 121]),
            ("brandColor", "#fff"), ("brandColor", "#FEFEFE"), ("brandColorDark", "#212121"),
            ("websiteURL", "http://example.invalid"), ("supportURL", "https://user@example.invalid"),
            ("privacyPolicyURL", "https://example.invalid/" + "a" * 1024),
            ("termsOfServiceURL", None), ("logo", "./assets/../logo.png"),
            ("composerIconDark", "./assets/missing.png"),
            ("hooks", []), ("mcpServers", {}), ("apps", "./.app.json"),
        ):
            with self.subTest(field=field):
                public, fallback = _manifests()
                public["extensions"]["com.openai"]["interface"][field] = value
                fallback["interface"][field] = value
                errors = []
                _check_identity(public, fallback, errors)
                self.assertTrue(errors, field)

    def test_portable_extension_and_compatibility_must_be_independently_complete(self) -> None:
        for section, key, value in (
            ("public", "$schema", "https://example.invalid"), ("public", "skills", "./skills/"),
            ("public", "version", "01.0.0"), ("public", "keywords", ["x"] * 26),
            ("public", "author", {"name": "Unrelated"}), ("public", "description", " "),
            ("public", "extensions", {}), ("public", "hooks", "./hooks"),
            ("extension", "requires_local_executor", 1), ("extension", "onboardingSkill", "../SKILL.md"),
            ("extension", "hooks", {}), ("extension", "mcpServers", {}), ("extension", "interface", None),
            ("fallback", "requires_local_executor", False), ("fallback", "extensions", {}),
            ("fallback", "skills", "C:/skills"), ("fallback", "apps", "./.app.json"),
        ):
            with self.subTest(section=section, key=key):
                public, fallback = _manifests()
                target = {"public": public, "fallback": fallback, "extension": public["extensions"]["com.openai"]}
                target[section][key] = value
                errors = []
                _check_identity(public, fallback, errors)
                self.assertTrue(errors)

    def test_png_decoder_checks_crc_structure_dimensions_and_bounded_pixels(self) -> None:
        def chunk(label: bytes, data: bytes) -> bytes:
            return struct.pack(">I", len(data)) + label + data + struct.pack(">I", zlib.crc32(label + data))

        def image(data: bytes, width=128, height=128) -> bytes:
            header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
            return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                    + chunk(b"IDAT", zlib.compress(data)) + chunk(b"IEND", b""))

        pixels = b"\0" * (128 * (128 * 4 + 1))
        valid = image(pixels)
        check_png(valid, 128)
        for invalid in (
            b"<svg/>", valid[:-1], valid + b"trailing", valid[:-1] + b"X", image(pixels, 128, 127),
            image(pixels, 47, 47), image(pixels, 4097, 4097), image(pixels[:-1]),
            image(b"\x05" + pixels[1:]), image(pixels * 10),
        ):
            with self.assertRaises((ValueError, zlib.error)):
                check_png(invalid, 128)

    def test_reject_ambiguous_skill_identity_invalid_yaml_and_unreviewed_imports(self) -> None:
        skill = ROOT / "skills/laneorchestrator"
        document = (skill / "SKILL.md").read_text(encoding="utf-8")
        agent = (skill / "agents/openai.yaml").read_text(encoding="utf-8")
        for broken in (
            document.replace("name:", "name: other\nname:", 1),
            document.replace("name: laneorchestrator", "name: laneorchestrator-setup", 1),
            document.replace("description:", "description: " + "x" * 1025),
            "---\nname: laneorchestrator\ndescription: true\n---\nbody",
            "---\nname: laneorchestrator\ndescription: Routing\n---\n  ",
        ):
            with self.assertRaises(ValueError):
                _check_skill("laneorchestrator", broken, agent)
        with self.assertRaises(ValueError):
            _check_skill("laneorchestrator", document, agent + "interface:\n")
        for source in ("from .missing_module import function", "import requests", "import socket", "from .. import x"):
            with self.assertRaises(PluginError):
                _check_imports("runtime.py", source)

    def test_plugin_ci_and_tag_provenance_are_separate_from_source_distribution(self) -> None:
        for workflow in ("ci", "release"):
            text = (ROOT / ".github/workflows" / (workflow + ".yml")).read_text(encoding="utf-8")
            self.assertIn('scripts/build_plugin.py --output "$RUNNER_TEMP/plugin"', text)
            self.assertIn('scripts/verify_plugin.py "$RUNNER_TEMP/plugin"', text)
            self.assertIn("steps.plugin-assets.outputs.zip", text)
            self.assertIn("steps.release-assets.outputs.zip", text)
            self.assertIn("scripts/verify_release.py", text)
            self.assertNotIn(ZIP_NAME, text)
            if workflow == "release":
                self.assertIn("release-plugin-", text)
                self.assertIn("subject-path: |", text)
                self.assertEqual(text.count("}}/plugin/plugin-SHA256SUMS"), 2)
                self.assertLess(text.index('mv "$RUNNER_TEMP/plugin/SHA256SUMS"'), text.index("scripts/verify_plugin.py"))
                self.assertLess(text.index("scripts/verify_plugin.py"), text.index("subject-path: |"))
                self.assertEqual(text.count("uses: actions/attest@"), 2)
            else:
                self.assertIn("candidate-plugin-", text)
                self.assertIn("}}/plugin/SHA256SUMS", text)
                self.assertNotIn("id-token: write", text)


@unittest.skipUnless(os.name == "posix", "archive tooling requires POSIX no-follow support")
class DirectoryArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.work = Path(cls.temporary.name).resolve()
        cls.original = cls.work / "original"
        cls.build = build_plugin(ROOT, cls.original)
        cls.records = plugin_members(ROOT)

    def test_reproducible_extracted_plugin_runs_with_no_external_packages_or_state(self) -> None:
        second = build_plugin(ROOT, self.work / "second")
        self.assertEqual(second.zip_path.name, ZIP_NAME)
        self.assertEqual(second.zip_path.read_bytes(), self.build.zip_path.read_bytes())
        self.assertEqual(second.sums_path.read_bytes(), f"{self.build.sha256}  {ZIP_NAME}\n".encode("ascii"))
        self.assertEqual(verify_plugin(self.original), self.build.sha256)
        second.sums_path.rename(second.sums_path.with_name("plugin-SHA256SUMS"))
        self.assertEqual(verify_plugin(second.zip_path.parent), self.build.sha256)
        with zipfile.ZipFile(second.zip_path) as archive:
            names = archive.namelist()
            self.assertIsNone(archive.testzip())
            self.assertEqual(names, sorted(set(names)))
            self.assertTrue(FILES.issubset(names))
            self.assertEqual({key for key in names if key.startswith("skills/")}, SKILL_FILES)
            self.assertEqual(len([key for key in names if key.startswith(UPSTREAM + "profiles/")]), 172)
            self.assertEqual(len(names), len(FILES) + 172)
            self.assertLess(second.zip_path.stat().st_size, MAX_BYTES)
            for key in names:
                self.assertNotRegex(key, r"(^|/)(?:\.agents|\.git|hooks|tests|benchmarks|reports|__pycache__|media)/")
                self.assertNotRegex(key, r"(^|/)\.?(?:app|mcp)\.json$|\.(?:mp4|gif|pyc|svg)$")
            self.assertIn(b"../../../docs/routing-v3.md", archive.read("skills/laneorchestrator/references/dispatch.md"))
            self.assertIn(b"/blob/main/", archive.read("docs/routing-v3.md"))

    @unittest.skipUnless(shutil.which("codex"), "local Codex CLI not installed")
    def test_codex_local_marketplace_installs_the_directory_zip_and_removes_its_cache(self) -> None:
        """Exercise the archive separately from the full-checkout marketplace test."""
        base = self.work / "codex-zip"
        home = base / "home"
        codex_home = home / ".codex"
        project = base / "unrelated workspace"
        market = base / "marketplace"
        plugin = market / "plugins/laneorchestrator"
        registry = market / ".agents/plugins/marketplace.json"
        for path in (codex_home, project, plugin, registry.parent, base / "tmp"):
            path.mkdir(mode=0o700, parents=True)
        env = {
            "HOME": str(home), "CODEX_HOME": str(codex_home), "PATH": os.defpath,
            "TMPDIR": str(base / "tmp"), "LANG": os.environ.get("LANG", "C"),
            "XDG_CONFIG_HOME": str(home / ".config"), "XDG_DATA_HOME": str(home / ".local/share"),
            "XDG_STATE_HOME": str(home / ".local/state"), "XDG_CACHE_HOME": str(home / ".cache"),
        }
        cli = shutil.which("codex")
        catalog = json.loads((ROOT / ".agents/plugins/marketplace.json").read_bytes())
        catalog["name"] = "laneorchestrator-zip-test"
        catalog["plugins"][0]["source"]["path"] = "./plugins/laneorchestrator"
        registry.write_text(json.dumps(catalog), encoding="utf-8")
        data = self.build.zip_path.read_bytes()
        self.assertEqual(data, zip_bytes(self.records))
        _extract(data, self.records, plugin)

        def run(*args: str) -> dict:
            result = subprocess.run(
                args, cwd=project, env=env, text=True, capture_output=True,
                stdin=subprocess.DEVNULL, timeout=30, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr[-1000:])
            return json.loads(result.stdout)

        key = "laneorchestrator@" + catalog["name"]
        run(cli, "plugin", "marketplace", "add", str(market), "--json")
        installed = run(cli, "plugin", "add", key, "--json")
        cache = Path(installed["installedPath"]).resolve()
        self.assertTrue(cache.is_relative_to(codex_home))
        for name, body in self.records.items():
            self.assertTrue((cache / name).is_file(), name)
            self.assertEqual((cache / name).read_bytes(), body, name)
        onboard = str(cache / "skills/laneorchestrator-setup/scripts/onboard.py")
        primary = str(cache / "skills/laneorchestrator/scripts/orchestrate.py")
        self.assertEqual(run(sys.executable, "-IB", onboard, "status", "--essential", "--json")["data"]["effective_roles"], {})
        self.assertEqual(run(sys.executable, "-IB", onboard, "activate", "status", "--json")["data"]["missing"], 172)
        self.assertEqual(run(sys.executable, "-IB", onboard, "first-task")["data"]["summary"]["path"], "investigate")
        route = run(
            sys.executable, "-IB", primary, "--objective", "Fix a heading", "--known-area",
            "--acceptance-criteria", "--files", "1", "--risk-assessment", "low", "--json",
        )
        self.assertEqual(route["data"]["route_card"]["execution"]["path"], "direct")
        self.assertFalse((codex_home / "agents").exists())
        self.assertFalse(any(project.iterdir()))
        run(cli, "plugin", "remove", key, "--json")
        self.assertFalse(cache.exists())
        run(cli, "plugin", "marketplace", "remove", catalog["name"], "--json")
        self.assertNotIn(catalog["name"], json.dumps(run(cli, "plugin", "marketplace", "list", "--json")))

    def test_archive_replaced_together_with_checksums_cannot_reach_extraction(self) -> None:
        altered = dict(self.records)
        altered["laneorchestrator/cli.py"] = b"raise RuntimeError('unexpected')\n"
        original = self.build.zip_path.read_bytes()
        link_zip = io.BytesIO()
        with zipfile.ZipFile(link_zip, "w") as archive:
            symlink = zipfile.ZipInfo("plugin.json")
            symlink.external_attr = (stat.S_IFLNK | 0o777) << 16
            archive.writestr(symlink, "../outside")
        duplicate = io.BytesIO()
        with warnings.catch_warnings(), zipfile.ZipFile(duplicate, "w") as archive:
            warnings.simplefilter("ignore", UserWarning)
            for key in ("plugin.json", "Plugin.json", "plugin.json"):
                archive.writestr(key, b"{}")
        hostile = (
            original + b"tail", original[:-1], original[:6] + b"\x01" + original[7:],
            zip_bytes(altered), duplicate.getvalue(), link_zip.getvalue(),
            zip_bytes({"nested/plugin.json": b"{}", "sibling": b"sibling"}),
            zip_bytes({"../outside": b"outside"}), zip_bytes({"C:/escape": b"outside"}),
            zip_bytes({"hooks/hooks.json": b"{}"}), zip_bytes({"plugin.json": b"{}"}),
        )
        # Reuse only the trusted source snapshot. Read each adversarial ZIP and
        # its recomputed checksum from disk with the real verifier.
        destination = self.work / "malformed"
        destination.mkdir()
        with mock.patch("scripts.verify_plugin.plugin_members", return_value=self.records), \
             mock.patch("scripts.verify_plugin._extract") as extract:
            for data in hostile:
                (destination / ZIP_NAME).write_bytes(data)
                digest = hashlib.sha256(data).hexdigest()
                (destination / "SHA256SUMS").write_bytes(f"{digest}  {ZIP_NAME}\n".encode())
                with self.assertRaisesRegex(PluginError, "canonical plugin"):
                    verify_plugin(destination)
            extract.assert_not_called()
        self.assertFalse((self.work / "outside").exists())

    def test_checksum_extra_files_links_and_oversized_inputs(self) -> None:
        destination = self.work / "tampered"
        shutil.copytree(self.original, destination)
        sums = destination / "SHA256SUMS"
        archive = destination / ZIP_NAME
        with mock.patch("scripts.verify_plugin.plugin_members", return_value=self.records):
            for invalid in (b"", sums.read_bytes() * 2, sums.read_bytes().replace(b"\n", b"\r\n")):
                sums.write_bytes(invalid)
                with self.assertRaisesRegex(PluginError, "SHA256SUMS"):
                    verify_plugin(destination)
            sums.write_bytes(self.build.sums_path.read_bytes())
            extra = destination / ".hidden"
            extra.write_text("private", encoding="utf-8")
            with self.assertRaisesRegex(PluginError, "exactly one"):
                verify_plugin(destination)
            extra.unlink()
            archive.unlink()
            archive.symlink_to(self.build.zip_path)
            with self.assertRaises(ValueError):
                verify_plugin(destination)
            archive.unlink()
            with archive.open("xb") as output:
                output.truncate(MAX_BYTES + 1)
            with self.assertRaisesRegex(ValueError, "exceeds"):
                verify_plugin(destination)

    def test_source_members_fail_closed_and_development_files_stay_out(self) -> None:
        source = self.work / "source"
        source.mkdir()
        for key, body in self.records.items():
            target = source / key
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(body)
        marketplace = ".agents/plugins/marketplace.json"
        (source / marketplace).parent.mkdir(parents=True)
        shutil.copyfile(ROOT / marketplace, source / marketplace)
        (source / ".env").write_text("local-only", encoding="utf-8")
        (source / "laneorchestrator/local.py").write_text("local", encoding="utf-8")
        self.assertEqual(plugin_members(source), self.records)
        for key, replacement in (
            ("NOTICE", b"no source attribution"), ("LICENSE", b"missing"),
            (UPSTREAM + "LICENSE", b"drift"), ("agents/laneorchestrator-router.toml", b"drift"),
            (UPSTREAM + "profiles/code-reviewer.toml", b"drift"),
            ("PRIVACY.md", b"Bearer " + b"a" * 26), ("TERMS.md", b"/" + b"Users" + b"/private-name/project"),
            ("SUPPORT.md", b"[broken](missing.md)"), ("SUPPORT.md", b"[escape](../../outside.md)"),
            ("laneorchestrator/cli.py", b"import unbundled_dependency"),
        ):
            with self.subTest(member=key):
                target = source / key
                target.write_bytes(replacement)
                with self.assertRaises(ValueError):
                    plugin_members(source)
                target.write_bytes(self.records[key])
        target = source / "NOTICE"
        target.unlink()
        target.symlink_to(source / "LICENSE")
        with self.assertRaises(ValueError):
            plugin_members(source)
        target.unlink()
        target.write_bytes(self.records["NOTICE"])
        os.link(target, self.work / "duplicate")
        with self.assertRaises(ValueError):
            plugin_members(source)
        (self.work / "duplicate").unlink()
        (source / "skills").rename(self.work / "outside-skills")
        (source / "skills").symlink_to(self.work / "outside-skills", target_is_directory=True)
        with self.assertRaises(ValueError):
            plugin_members(source)


if __name__ == "__main__":
    unittest.main()
