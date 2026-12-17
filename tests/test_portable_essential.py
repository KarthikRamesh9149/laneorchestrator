"""Essential remains usable without POSIX descriptor or mutation support."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager, nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from laneorchestrator import activation, doctor, security, voltagent
from laneorchestrator.diagnostics import Level


ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def portable_reads():
    if not hasattr(os, "O_NOFOLLOW"):
        yield
        return
    with mock.patch.object(os, "O_NOFOLLOW", os.O_NOFOLLOW):
        del os.O_NOFOLLOW
        yield


class PortableEssentialTests(unittest.TestCase):
    def test_windows_compares_birth_time_across_apis_and_change_time_within_one_api(self):
        attrs = dict(st_mode=stat.S_IFREG | 0o600, st_nlink=1, st_ctime_ns=23, st_mtime_ns=19,
                     st_birthtime_ns=17, st_uid=0, st_dev=1, st_size=32, st_ino=5)
        def identity(**override):
            return security._read_file_identity(SimpleNamespace(**dict(attrs, **override)), False)

        with mock.patch.object(os, "name", "nt"):
            self.assertEqual(identity(), identity(st_ctime_ns=17))
            for key in ("st_birthtime_ns", "st_ino", "st_dev", "st_size", "st_mtime_ns"):
                self.assertNotEqual(identity(), identity(**{key: 401}))
        with mock.patch.object(os, "name", "posix"), mock.patch.object(os, "geteuid", return_value=0, create=True):
            self.assertNotEqual(identity(), identity(st_ctime_ns=17))

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.home = self.root / "clean home"
        self.home.mkdir(mode=0o700)
        self.state = self.home / "laneorchestrator"
        self.agents = self.home / "agents"

    def command(self, *args):
        driver = (
            "import os,runpy,sys\n"
            "if hasattr(os, 'O_NOFOLLOW'): del os.O_NOFOLLOW\n"
            "sys.path.insert(0,sys.argv.pop(1))\n"
            "runpy.run_module('laneorchestrator',run_name='__main__')"
        )
        env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                   CODEX_HOME=str(self.home), PATH="")
        result = subprocess.run(
            [sys.executable, "-ISB", "-c", driver, str(ROOT), *args, "--json"],
            cwd=self.root, env=env, stdin=subprocess.DEVNULL, capture_output=True,
            text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stdout[:1600] + result.stderr[:400])
        self.assertEqual(result.stderr, "")
        payload = json.loads(result.stdout)
        self.assertTrue(payload["ok"])
        return payload

    def test_essential_doctor_checks_the_bundle_without_a_cli_or_user_state(self):
        result = self.command("doctor", "--essential")
        levels = {item["code"]: item["level"] for item in result["diagnostics"]}
        for code in ("PLUGIN_MANIFEST", "BUNDLED_PROFILES", "CAPABILITY_DISCOVERY",
                     "STATE_PATH_SAFETY", "CONFIG_SCHEMA"):
            self.assertEqual(levels[code], "PASS")
        self.assertFalse(result["data"]["cli_probed"])
        self.assertFalse(result["data"]["global_profiles_checked"])
        self.assertEqual(list(self.home.iterdir()), [])

    def test_portable_setup_reads_catalogue_without_granting_dispatch(self):
        from tests.test_catalogue import MODELS

        catalogue = self.root / "host models.json"
        catalogue.write_text(json.dumps(MODELS), encoding="utf-8")
        catalogue.chmod(0o600)
        for path in (catalogue.name, str(catalogue)):
            result = self.command("policy", "--host-models", path)["data"]
            self.assertIn("persistent", result["catalogue"]["gpt-6.3-astra"]["modes"])
            self.assertFalse(result["runtime_observed"])
        self.assertEqual(list(self.home.iterdir()), [])

    def test_portable_catalogue_stays_bounded_and_rejects_redirects(self):
        from laneorchestrator.cli import _read_json, _read_report_input

        file = self.root / "test.json"
        file.write_bytes(b"{}")
        file.chmod(0o600)
        with portable_reads():
            self.assertEqual(_read_report_input(file, 2), {})
            with self.assertRaises(security.SecurityError):
                _read_report_input(file, 1)
            with self.assertRaises(security.SecurityError):
                _read_report_input(self.home / ".." / file.name, 2)
            with self.assertRaises(security.SecurityError):
                _read_json(file)
            alias = self.root / "alias.json"
            os.link(file, alias)
            with self.assertRaises(security.SecurityError):
                _read_report_input(alias, 2)

    def test_portable_inventory_verifies_the_pinned_pack(self):
        inventory = self.command("voltagent", "inventory")["data"]
        self.assertEqual(inventory["agent_count"], 172)
        self.assertEqual(inventory["upstream_commit"], voltagent.UPSTREAM_COMMIT)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_clean_activation_status_reports_the_verified_count_and_permits_no_mutation(self):
        for present in (False, True):
            if present:
                self.agents.mkdir()
            with self.subTest(agents_directory=present):
                data = self.command("activate", "status", "--project", str(self.root))["data"]
                self.assertFalse(data["platform_supported"])
                self.assertEqual(data["host_loaded"], "unknown")
                self.assertEqual(data["agent_count"], 172)
                self.assertEqual(len(set(data["available_ids"])), 172)
                self.assertEqual((data["installed"], data["missing"]), (0, 172))
                self.assertFalse(self.state.exists())
        with portable_reads():
            self.assertFalse(security.platform_mutation_supported()[0])
            with self.assertRaises(security.SecurityError):
                activation.preview(self.state, self.agents, "complete")
            with self.assertRaises(security.SecurityError):
                security.read_regular_nofollow(ROOT / "plugin.json", 65536)
        self.assertEqual(list(self.agents.iterdir()), [])
        self.assertFalse(self.state.exists())

    def test_reparse_files_and_ancestors_are_rejected_before_inspection(self):
        source = voltagent._source_root()
        profile = next((source / "profiles").rglob("*.toml"))
        original = Path.lstat
        for path in (ROOT / ".codex-plugin", ROOT / "plugin.json", ROOT / "agents",
                     source / "LICENSE", source / "profiles", profile.parent, profile):
            def reparse(candidate):
                info = original(candidate)
                if candidate == path:
                    return SimpleNamespace(st_mode=info.st_mode, st_file_attributes=0x400)
                return info

            with self.subTest(path=path.name), portable_reads(), mock.patch.object(Path, "lstat", reparse):
                if path in (ROOT / ".codex-plugin", ROOT / "plugin.json"):
                    self.assertEqual(doctor.check_manifests(ROOT)[0].level, Level.FAIL)
                else:
                    with self.assertRaises(voltagent.PackError):
                        voltagent.pack_inventory()

    def test_occupied_or_uninspectable_destination_leaves_counts_unknown(self):
        self.agents.mkdir()
        existing = self.agents / "custom.toml"
        existing.write_bytes(b"untouched")
        with portable_reads():
            for context in (nullcontext(), mock.patch.object(
                    activation, "read_directory_nofollow", side_effect=PermissionError)):
                with context:
                    data = activation.status(self.state, self.agents).data
                    self.assertEqual((data["installed"], data["missing"]), (None, None))
                    self.assertEqual(len(data["available_ids"]), 172)
                    self.assertIn("unavailable", data["reason"].lower())
        self.assertEqual(existing.read_bytes(), b"untouched")
        self.assertFalse(self.state.exists())

    def test_actual_linked_bundle_and_unavailable_destination_do_not_claim_evidence(self):
        alias = self.root / "linked"
        try:
            alias.symlink_to(ROOT, target_is_directory=True)
        except OSError as error:
            self.skipTest("this host cannot create directory symlinks: " + str(error))
        self.agents.symlink_to(self.root, target_is_directory=True)
        linked_file = self.root / "plugin.json"
        linked_file.symlink_to(ROOT / "plugin.json")
        with portable_reads():
            with self.assertRaises(security.SecurityError):
                security.read_bundled_asset(linked_file, 65536)
            self.assertEqual([item.level for item in doctor.check_manifests(alias)], [Level.FAIL, Level.FAIL])
            with mock.patch.object(voltagent, "_repository_root", return_value=alias):
                with self.assertRaises(voltagent.PackError):
                    voltagent.pack_inventory()
            data = activation.status(self.state, self.agents).data
            self.assertEqual((data["installed"], data["missing"]), (None, None))
            self.assertIn("unavailable", data["reason"].lower())
        self.assertFalse(self.state.exists())
