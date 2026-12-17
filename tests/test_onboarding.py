"""Run the same isolated helper a host uses, with no real Codex home or CLI."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from laneorchestrator import __version__
from laneorchestrator.activation import status
from laneorchestrator.voltagent import PACK_PREFIX

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "laneorchestrator-setup" / "scripts" / "onboard.py"


class OnboardingTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="setup host ")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.home = self.root / "private home"
        self.home.mkdir(mode=0o700)
        self.project = self.root / "unrelated project"
        self.project.mkdir(mode=0o700)
        self.environment = dict(os.environ, HOME=str(self.root), CODEX_HOME=str(self.home),
                                PYTHONPATH=str(self.project), PATH="", PYTHONDONTWRITEBYTECODE="1")
        # A project-local module must never shadow the installed plugin.
        (self.project / "laneorchestrator.py").write_text("raise RuntimeError('spoofed')\n", encoding="utf-8")
        (self.project / "pyproject.toml").write_text("untrusted content", encoding="utf-8")
        (self.project / "pyproject.toml").chmod(0o600)

    def execute(self, *args, script=SCRIPT, stdin="", flags="-IB"):
        return subprocess.run(
            [sys.executable, flags, str(script), *args], env=self.environment,
            cwd=self.project, text=True, input=stdin, capture_output=True, timeout=30,
        )

    def command(self, *args, success=True, **options):
        result = self.execute(*args, "--json", **options)
        self.assertFalse(result.stderr, result.stderr)
        self.assertEqual(result.returncode == 0, success, result.stdout)
        response = json.loads(result.stdout)
        self.assertEqual(response["ok"], success)
        return response

    def test_installed_script_resolves_package_and_exercises_read_only_first_task(self):
        version = self.command("version")["data"]
        self.assertEqual(version["package_version"], __version__)
        self.assertEqual(version["manifest_version"], __version__)
        default = json.loads(self.execute().stdout)["data"]
        self.assertEqual(default["destination"], str(self.home / "agents"))
        result = self.execute("first-task")
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)["data"]["summary"]
        self.assertEqual(summary["path"], "investigate")
        self.assertIn("no edits", summary["checks"])
        self.assertEqual(list(self.home.iterdir()), [])
        self.assertEqual(sorted(path.name for path in self.project.iterdir()),
                         ["laneorchestrator.py", "pyproject.toml"])

    def test_compact_check_skips_project_and_preserves_counts_and_uncertainty(self):
        result = self.command("check")
        data = result["data"]
        self.assertEqual(data["version"], __version__)
        self.assertEqual(data["manifest"], __version__)
        self.assertEqual(data["specialists"]["available"], 172)
        self.assertEqual(data["specialists"]["installed"], 0)
        self.assertEqual(data["specialists"]["host_loaded"], "unknown")
        if os.name == "posix":
            self.assertEqual(data["specialists"]["legacy_mcp"], 0)
            self.assertEqual(data["specialists"]["legacy_model_pinned"], 0)
        self.assertEqual(data["settings"], "defaults")
        self.assertEqual(data["changes"], 0)
        self.assertEqual(data["example"]["path"], "investigate")
        self.assertIn("no edits", data["example"]["checks"])
        self.assertFalse(any("Clarify" in r for r in data["example"]["reasons"]))
        self.assertIn("MODEL_ENTITLEMENT", data["checks"]["UNKNOWN"])
        self.assertNotIn("pyproject.toml", str(result))
        self.assertNotIn("available_ids", str(result))
        self.assertNotIn("python-pro", str(result))
        self.assertNotIn(str(self.root), str(result))
        self.assertLess(len(json.dumps(result)), 1800)
        self.assertEqual(list(self.home.iterdir()), [])
        for extra in ("--project", "apply", "--approval"):
            denied = self.execute("check", extra, "untrusted", "--json")
            self.assertNotEqual(denied.returncode, 0)
            self.assertNotIn("untrusted", denied.stderr + denied.stdout)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_compact_check_stops_on_unsafe_state_without_returning_private_data(self):
        self.environment["CODEX_HOME"] = ""
        result = self.command("check", success=False)
        self.assertTrue(result["errors"])
        self.assertNotIn("example", result["data"])
        self.assertNotIn(str(self.root), str(result))
        self.assertFalse((self.root / ".codex").exists())

    def test_damaged_package_check_does_not_reveal_paths_or_fall_back_to_project(self):
        plugin = self.root / "local plugin"
        helper = plugin / SCRIPT.relative_to(ROOT)
        helper.parent.mkdir(parents=True)
        shutil.copyfile(SCRIPT, helper)
        shutil.copyfile(ROOT / "plugin.json", plugin / "plugin.json")
        package = plugin / "laneorchestrator"
        package.mkdir()
        for source in (ROOT / "laneorchestrator").glob("*.py"):
            if source.name != "diagnostics.py":
                shutil.copyfile(source, package / source.name)
        self.assertEqual(self.execute("check", "--json", script=helper).returncode, 3)
        for relative in ("skills/laneorchestrator/SKILL.md", "skills/laneorchestrator/scripts/orchestrate.py",
                         "skills/laneorchestrator-setup/SKILL.md"):
            (plugin / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, plugin / relative)
        result = self.execute("check", "--json", script=helper)
        self.assertEqual(result.returncode, 3)
        self.assertEqual(result.stderr, "")
        self.assertNotIn(str(self.root), result.stdout)
        doc = json.loads(result.stdout)
        self.assertFalse(doc["ok"])
        self.assertEqual(doc["errors"][0]["code"], "PACKAGE_UNAVAILABLE")
        self.assertEqual(list(self.home.iterdir()), [])

    def test_essential_needs_neither_legacy_controls_nor_a_shell_cli(self):
        result = self.command("doctor", "--essential")
        self.assertEqual(result["data"], {"scope": "essential", "cli_probed": False,
                                          "global_profiles_checked": False})
        statuses = {d["code"]: d["level"] for d in result["diagnostics"]}
        self.assertNotIn("CODEX_CLI", statuses)
        self.assertNotIn("INSTALLED_PROFILES", statuses)
        for code in ("PLUGIN_MANIFEST", "CONFIG_SCHEMA", "STATE_PATH_SAFETY", "CAPABILITY_DISCOVERY"):
            self.assertEqual(statuses[code], "PASS")
        self.assertEqual(statuses["MODEL_ENTITLEMENT"], "UNKNOWN")
        self.assertEqual(list(self.home.iterdir()), [])

    def test_read_only_environment_checks_do_not_probe_a_model_or_require_a_profile_install(self):
        result = self.execute("doctor", "--json")
        diagnostics = {entry["code"]: entry for entry in json.loads(result.stdout)["diagnostics"]}
        self.assertEqual(diagnostics["CODEX_CLI"]["evidence"]["probe"], "missing")
        self.assertEqual(diagnostics["PLUGIN_MANIFEST"]["level"], "PASS")
        snapshot = json.loads(self.execute("status", "--json").stdout)
        self.assertEqual(snapshot["data"]["config_source"], "defaults")
        self.assertTrue(all(value == "missing" for value in snapshot["data"]["managed_profile_state"].values()))
        data = self.command("activate", "preview", "--tier", "essential")["data"]
        self.assertFalse(data["approval_required"])
        self.assertEqual(data["change_count"], 0)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_unsupported_commands_and_nonisolated_invocations_stop_without_installing(self):
        for args, flags in ((["setup"], "-IB"), (["configure", "preview"], "-IB"),
                            (["activate", "preview", "--tier", "complete"], "-B")):
            with self.subTest(args=args):
                result = self.execute(*args, flags=flags, stdin="yes\n")
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_empty_override_cannot_redirect_preview_to_the_default_home(self):
        self.environment["CODEX_HOME"] = ""
        result = self.command("activate", "preview", "--tier", "complete", success=False)
        self.assertEqual(result["errors"][0]["code"], "SECURITY_REFUSED")
        self.assertFalse((self.root / ".codex").exists())
        self.assertEqual(list(self.home.iterdir()), [])

    @unittest.skipUnless(os.name == "posix", "POSIX symlink checks")
    def test_a_link_to_the_installed_skill_uses_its_own_package(self):
        link = self.root / "linked skill"
        link.symlink_to(SCRIPT.parents[1], target_is_directory=True)
        response = self.command("version", script=link / "scripts" / SCRIPT.name)
        self.assertEqual(response["data"]["version"], __version__)
        self.assertEqual(list(self.home.iterdir()), [])

    @unittest.skipUnless(os.name == "posix", "POSIX profile activation")
    def test_two_step_conversation_and_verification_across_separate_processes(self):
        initial = self.command("activate", "status", "--project", str(self.project))["data"]
        self.assertEqual(initial["installed"], 0)
        self.assertEqual(initial["signals"], ["pyproject.toml"])
        self.assertEqual(len(initial["available_ids"]), 172)
        preview = self.command("activate", "preview", "--tier", "recommended", "--summary",
                               "--project", str(self.project), stdin="yes\n")["data"]
        self.assertEqual(preview["ids"], initial["recommended_ids"])
        self.assertEqual(preview["change_count"], 3)
        self.assertTrue(preview["approval_required"])
        self.assertTrue(Path(preview["review_path"]).is_file())
        self.assertFalse((self.home / "agents").exists())
        token, approval = preview["token"], "approve:" + preview["approval_digest"]
        missing = self.command("activate", "apply", "--token", token, stdin="yes\n", success=False)
        self.assertEqual(missing["errors"][0]["code"], "INVALID_ARGUMENTS")
        invalid = self.command("activate", "apply", "--token", token, "--approval", "yes", success=False)
        self.assertEqual(invalid["errors"][0]["code"], "PLAN_INVALID")
        self.assertFalse((self.home / "agents").exists())
        applied = self.command("activate", "apply", "--token", token, "--approval", approval)
        self.assertTrue(applied["data"]["disk_verified"])
        self.assertEqual(applied["data"]["host_loaded"], "unknown")
        self.assertNotIn(token, json.dumps(applied))
        self.assertNotIn(approval, json.dumps(applied))
        final = self.command("activate", "status")["data"]
        self.assertEqual(final["installed_ids"], preview["ids"])
        repeated = self.command("activate", "apply", "--token", token, "--approval", approval, success=False)
        self.assertEqual(repeated["errors"][0]["code"], "PLAN_CONSUMED")
        prior = self.command("activate", "preview", "--tier", "recommended", "--project", str(self.project))["data"]
        self.assertFalse(prior["approval_required"])
        self.assertNotIn("token", prior)
        self.assertFalse((self.project / ".laneorchestrator").exists())
        self.assertFalse((self.home / "config.toml").exists())

    @unittest.skipUnless(os.name == "posix", "POSIX profile activation")
    def test_cancelled_preview_never_applies_and_nothing_is_written_outside_the_chosen_home(self):
        data = self.command("activate", "preview", "--tier", "custom", "--id", "golang-pro")["data"]
        token = data["token"]
        denied = self.command("activate", "cancel", "--token", token)
        self.assertTrue(denied["data"]["cancelled"])
        result = self.command("activate", "apply", "--token", token, "--approval",
                              "approve:" + data["approval_digest"], success=False)
        self.assertEqual(result["errors"][0]["code"], "PLAN_CONSUMED")
        self.assertFalse((self.root / ".codex").exists())
        self.assertFalse((self.home / "agents").exists())
        self.assertFalse(list(self.root.rglob(PACK_PREFIX + "*.toml")))

    @unittest.skipUnless(os.name == "posix", "POSIX profile activation")
    def test_parallel_application_of_one_approval_only_succeeds_once(self):
        data = self.command("activate", "preview", "--tier", "custom", "--group", "docs")["data"]
        command = [sys.executable, "-IB", str(SCRIPT), "activate", "apply", "--token", data["token"],
                   "--approval", "approve:" + data["approval_digest"], "--json"]
        processes = [
            subprocess.Popen(command, cwd=self.project, env=self.environment, text=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            for _ in range(2)
        ]
        try:
            responses = []
            for process in processes:
                out, err = process.communicate(timeout=30)
                self.assertEqual(err, "")
                responses.append(json.loads(out))
        finally:
            for process in processes:
                if process.poll() is None:
                    process.kill()
                    process.communicate()
        self.assertEqual(sum(response["ok"] for response in responses), 1)
        failure, = [response for response in responses if not response["ok"]]
        self.assertEqual(failure["errors"][0]["code"], "PLAN_CONSUMED")
        self.assertEqual(status(self.home / "laneorchestrator", self.home / "agents").data["installed_ids"],
                         tuple(data["ids"]))


if __name__ == "__main__":
    unittest.main()
