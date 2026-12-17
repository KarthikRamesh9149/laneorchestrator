"""Default routing profiles and exact upgrades from the released v0.3.0 files."""

from __future__ import annotations

import hashlib
import io
import json
import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from laneorchestrator import profiles
from laneorchestrator.config import load_config
from laneorchestrator.setup import build_preview, readiness, run_interactive
from laneorchestrator.voltagent import render_pack


ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT / "tests" / "fixtures" / "profiles" / "v0.3.0"
PREVIOUS = {name: (RELEASE / name).read_bytes() for name in profiles.PROFILE_NAMES}


class _TTY(io.StringIO):
    def isatty(self) -> bool:
        return True


class ProfileGuidanceTests(unittest.TestCase):
    def test_profiles_share_policy_and_never_choose_a_model_by_name(self) -> None:
        for name in profiles.PROFILE_NAMES:
            with self.subTest(name=name):
                text = (ROOT / "agents" / name).read_text(encoding="utf-8")
                self.assertIn(profiles.DYNAMIC_MARKER, text)
                self.assertNotRegex(text, r"(?m)^(model|model_reasoning_effort)\s*=")
                self.assertNotRegex(text, r"router-approved|\b(Astra|Luna|Terra|Sol)\b")
                self.assertIn("same versioned policy", text)
                self.assertIn("Inherit the selected model and reasoning effort", text)
                self.assertIn("Do not spawn", text)
                self.assertIn("grants no permissions", text)
        router = (ROOT / "agents" / "laneorchestrator-router.toml").read_text()
        self.assertIn("direct work", router)
        self.assertIn("concrete benefit", router)
        self.assertIn("8 launches", router)
        self.assertIn("2 concurrent", router)
        self.assertIn("1 retry", router)
        self.assertIn("independent review", router)
        reviewer = (ROOT / "agents" / "laneorchestrator-sol-reviewer.toml").read_text()
        self.assertIn("read-only", reviewer)
        self.assertIn("insufficient evidence", reviewer)
        self.assertIn("fingerprint", reviewer)

    def test_intact_preview_profiles_can_upgrade_but_edits_are_refused(self) -> None:
        for name in profiles.PROFILE_NAMES:
            current = (ROOT / "agents" / name).read_bytes()
            preview = current.replace(b"laneorchestrator 0.4.0", b"laneorchestrator 0.3.0", 1).replace(
                b"Use routing v3 by default. Budget for verification",
                b"For the opt-in v3 preview, budget for verification")
            self.assertTrue(profiles.is_adoptable_profile(name, preview), name)
            self.assertFalse(profiles.is_adoptable_profile(name, preview + b" "), name)

    def test_only_intact_release_bytes_are_eligible(self) -> None:
        for name, content in PREVIOUS.items():
            with self.subTest(name=name):
                self.assertTrue(profiles.is_adoptable_profile(name, content))
                for variant in (content + b" ", content.split(b"\n", 1)[1],
                                profiles.MANAGED_MARKER.encode() + content):
                    self.assertFalse(profiles.is_adoptable_profile(name, variant))


@unittest.skipUnless(os.name == "posix", "profile mutations require POSIX")
class ProfileUpgradeTests(unittest.TestCase):
    def setUp(self) -> None:
        home = tempfile.TemporaryDirectory(prefix="lane-upgrade-")
        self.addCleanup(home.cleanup)
        self.home = Path(home.name).resolve()
        self.agents = self.home / "agents"
        self.state = self.home / "laneorchestrator"
        self.agents.mkdir(mode=0o700)
        self.state.mkdir(mode=0o700)
        self.config = load_config(self.state)

    def lifecycle(self, action: str) -> None:
        token, preview = profiles.preview_profiles(action, self.config, self.agents, self.state)
        result = profiles.apply_profiles(
            action, token, self.agents, self.state,
            approval="approve:" + preview.data["approval_digest"],
        )
        self.assertEqual(result.data["change_count"], 4)

    def seed(self, *, managed: bool) -> None:
        if managed:
            # Produce an authentic receipt using the existing lifecycle.
            with mock.patch.object(profiles, "render_profiles", return_value=PREVIOUS), \
                    mock.patch.object(profiles, "TEMPLATE_VERSION", "0.3.0"):
                self.lifecycle("install")
        else:
            for name, content in PREVIOUS.items():
                (self.agents / name).write_bytes(content)

    def assert_upgraded(self, action: str) -> None:
        receipt = json.loads((self.state / profiles.RECEIPT_NAME).read_bytes())
        self.assertEqual({entry["name"] for entry in receipt["profiles"]}, set(PREVIOUS))
        for entry in receipt["profiles"]:
            name = entry["name"]
            self.assertEqual(entry["operation"], action)
            self.assertEqual(entry["template_version"], "0.4.0")
            digest = hashlib.sha256(PREVIOUS[name]).hexdigest()
            self.assertEqual(entry["prior_backup_sha256"], digest)
            backup = self.state / "backups" / (name + "." + digest + ".bak")
            self.assertEqual(backup.read_bytes(), PREVIOUS[name])
            self.assertEqual(stat.S_IMODE(backup.stat().st_mode), 0o600)
            self.assertEqual((self.agents / name).read_bytes(), (ROOT / "agents" / name).read_bytes())

    def test_lifecycle_adopts_intact_unreceipted_release(self) -> None:
        self.seed(managed=False)
        self.lifecycle("adopt")
        self.assert_upgraded("adopt")

    def test_lifecycle_updates_managed_release(self) -> None:
        self.seed(managed=True)
        self.lifecycle("update")
        self.assert_upgraded("update")

    def test_setup_updates_managed_release_after_confirmation_without_pack_churn(self) -> None:
        self.seed(managed=True)
        for name, content in render_pack().items():
            (self.agents / name).write_bytes(content)
            (self.agents / name).chmod(0o600)
        self.assertFalse(readiness(ROOT, self.state, self.agents)["already_configured"])
        output = _TTY()
        result = run_interactive(ROOT, self.state, self.agents, _TTY("no\n"), output)
        self.assertTrue(result.data["cancelled"])
        self.assertIn("Update 4 control profiles", output.getvalue())
        self.assertIn("routing v3 by default", output.getvalue())
        self.assertIn("backups", output.getvalue())
        self.assertFalse((self.state / "backups").exists())
        self.assertEqual({name: (self.agents / name).read_bytes() for name in PREVIOUS}, PREVIOUS)
        result = run_interactive(ROOT, self.state, self.agents, _TTY("yes\n"), _TTY())
        self.assertTrue(result.ok, result.errors)
        self.assertEqual(result.data["specialist_changes"], 0)
        self.assert_upgraded("update")
        self.assertTrue(readiness(ROOT, self.state, self.agents)["already_configured"])

    def test_setup_adopts_intact_release_and_installs_missing_pack(self) -> None:
        self.seed(managed=False)
        output = _TTY()
        result = run_interactive(ROOT, self.state, self.agents, _TTY("yes\n"), output)
        self.assertTrue(result.ok, result.errors)
        self.assertIn("Adopt 4 control profiles", output.getvalue())
        self.assertEqual(result.data["specialist_changes"], 172)
        self.assert_upgraded("adopt")

    def test_setup_and_lifecycle_refuse_an_unmanaged_edit(self) -> None:
        self.seed(managed=False)
        self.check_edit_refused("adopt")

    def test_setup_and_lifecycle_refuse_a_managed_edit(self) -> None:
        self.seed(managed=True)
        self.check_edit_refused("update")

    def check_edit_refused(self, action: str) -> None:
        name = profiles.PROFILE_NAMES[0]
        edited = PREVIOUS[name] + b"# my instruction\n"
        (self.agents / name).write_bytes(edited)
        with self.assertRaises(profiles.ProfileConflict):
            profiles.preview_profiles(action, self.config, self.agents, self.state)
        result = run_interactive(ROOT, self.state, self.agents, _TTY("yes\n"), _TTY())
        self.assertFalse(result.ok)
        self.assertEqual(result.errors[0]["code"], "SETUP_REFUSED")
        self.assertEqual({n: (self.agents / n).read_bytes() for n in PREVIOUS},
                         {**PREVIOUS, name: edited})
        self.assertFalse((self.state / "backups").exists())

    def test_apply_rejects_changes_after_upgrade_preview(self) -> None:
        self.seed(managed=True)
        preview = build_preview(self.state, self.agents)
        name = profiles.PROFILE_NAMES[0]
        edited = PREVIOUS[name] + b"# late edit\n"
        (self.agents / name).write_bytes(edited)
        with self.assertRaises(profiles.ProfileConflict):
            profiles.apply_profiles(
                preview.profile_action, preview.profile_token, self.agents, self.state,
                approval="approve:" + preview.profile_approval_digest,
            )
        self.assertEqual((self.agents / name).read_bytes(), edited)
        self.assertFalse(list((self.state / "backups").glob("*.bak")))

    def test_failed_backup_cannot_publish_any_replacement(self) -> None:
        self.seed(managed=False)
        preview = build_preview(self.state, self.agents)
        written = []
        original = profiles._write_at_locked

        def fail_backup(parent_fd, name, content):
            if name.endswith(".bak"):
                raise OSError("backup unavailable")
            written.append(name)
            original(parent_fd, name, content)

        with mock.patch.object(profiles, "_write_at_locked", side_effect=fail_backup):
            with self.assertRaisesRegex(profiles.ProfileConflict, "backup unavailable"):
                profiles.apply_profiles(
                    preview.profile_action, preview.profile_token, self.agents, self.state,
                    approval="approve:" + preview.profile_approval_digest,
                )
        self.assertEqual(written, [])
        self.assertFalse((self.state / profiles.RECEIPT_NAME).exists())
        self.assertEqual({name: (self.agents / name).read_bytes() for name in PREVIOUS}, PREVIOUS)
