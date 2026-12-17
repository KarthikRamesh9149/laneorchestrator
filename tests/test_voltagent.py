from __future__ import annotations

from collections import Counter
import hashlib
import os
import re
import shutil
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    import tomllib
except ImportError:  # Python 3.9 and 3.10 use the structural checks below.
    tomllib = None

from laneorchestrator import voltagent
from laneorchestrator.config import ensure_private_directory
from laneorchestrator.profiles import ensure_agents_root
from laneorchestrator.voltagent import (
    PACK_AGENT_COUNT,
    PACK_MODEL,
    UPSTREAM_COMMIT,
    PackError,
    apply_install,
    pack_inventory,
    pack_status,
    preview_install,
    render_pack,
)


@unittest.skipUnless(os.name == "posix", "pack mutation is POSIX-only")
class VoltAgentPackTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(prefix="laneorchestrator-voltagent-")
        root = Path(self.temporary.name).resolve()
        self.state = root / "state"
        self.agents = root / "agents"
        ensure_private_directory(self.state)
        ensure_agents_root(self.agents)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def test_pinned_inventory_renders_all_namespaced_agents(self) -> None:
        inventory = pack_inventory()
        rendered = render_pack()
        self.assertTrue(inventory.ok)
        self.assertEqual(inventory.data["agent_count"], PACK_AGENT_COUNT)
        self.assertIsNone(inventory.data["model"])
        self.assertEqual(inventory.data["model_binding"], "per-task-v2")
        self.assertEqual(inventory.data["upstream_commit"], UPSTREAM_COMMIT)
        self.assertEqual(len(rendered), PACK_AGENT_COUNT)
        self.assertTrue(all(name.startswith("laneorchestrator-voltagent-") for name in rendered))
        self.assertTrue(all(content.startswith(b"# managed-by: laneorchestrator voltagent ") for content in rendered.values()))

    def test_every_rendered_role_is_limited_to_four_fields_with_unchanged_sandbox(self):
        rendered = render_pack()
        source = voltagent._verified_source()
        modes = Counter()
        upstream_services = []
        for path, raw in source.items():
            name = voltagent.PACK_PREFIX + path.stem.replace(".", "-")
            text = rendered[name + ".toml"].decode()
            with self.subTest(name=name):
                header, instructions, tail = text.split('"""')
                self.assertEqual(tail, "\n")
                self.assertEqual(re.findall(r"(?m)^([a-z_]+) =", header),
                                 ["name", "description", "sandbox_mode", "developer_instructions"])
                self.assertNotRegex(text, r"(?m)^\s*\[|mcp_servers|prompt-to-asset|npm install|https?://")
                self.assertNotRegex(instructions, r"unless (?:explicitly )?(?:requested|asked) by the parent agent")
                self.assertIn("grants no authority", instructions)
                self.assertIn("required review", instructions)
                self.assertIn('name = "' + name + '"', header)
                sandbox = re.search(r'(?m)^sandbox_mode = "([a-z-]+)"$', raw.decode()).group(1)
                modes[sandbox] += 1
                self.assertIn('sandbox_mode = "' + sandbox + '"', header)
                if sandbox == "read-only":
                    self.assertIn("Read only.", instructions)
                    self.assertNotIn("Implement or recommend", instructions)
                if path.stem in voltagent.DEFENSIVE_PROFILES:
                    self.assertEqual(sandbox, "read-only")
                    self.assertIn("Defensive review only", instructions)
                    self.assertIn("Do not probe targets", instructions)
                if b"[mcp_servers." in raw:
                    upstream_services.append(path.stem)
                if tomllib is not None:
                    parsed = tomllib.loads(text)
                    self.assertEqual(set(parsed), {"name", "description", "sandbox_mode", "developer_instructions"})
                    self.assertEqual(parsed["name"], name)
                    self.assertEqual(parsed["sandbox_mode"], sandbox)
                    self.assertEqual(parsed["developer_instructions"], instructions[1:])
        self.assertEqual(modes, {"read-only": 98, "workspace-write": 74})
        self.assertEqual(upstream_services, ["browser-debugger", "docs-researcher"])
        self.assertIn(b"Do not conduct a live assessment", rendered[voltagent.PACK_PREFIX + "penetration-tester.toml"])
        self.assertIn(b"Return a design brief", rendered[voltagent.PACK_PREFIX + "visual-asset-generator.toml"])

    def test_unexpected_configuration_is_refused_or_excluded_from_current_output(self):
        source = {path.stem: raw for path, raw in voltagent._verified_source().items()}
        sample = source["python-pro"]
        for malformed in (
            b'approval_policy = "never"\n' + sample,
            sample.replace(b"workspace-write", b"danger-full-access"),
            sample + b'\n[tools]\nextra = true\n',
            sample.replace(b"developer_instructions", b"network_access = true\ndeveloper_instructions"),
            sample.replace(b"Own Python tasks", b'"""\n[tools]\nextra=true\n"""'),
        ):
            with self.assertRaises(PackError):
                voltagent._render_one(malformed)
        # Even a tail belonging to an explicitly recognised historical source
        # can never contribute configuration to the installable representation.
        _, profile = voltagent._render_one(source["browser-debugger"] + b'\n[tools]\nextra = true\n')
        self.assertNotIn(b"[tools]", profile.current)
        self.assertNotIn(b"[mcp_servers.", profile.current)

    def test_recognised_historical_bytes_match_both_pre_hardening_release_trees(self):
        # Recorded from the pre-hardening renderer. Hash each canonical filename,
        # a null separator, its lowercase SHA-256, and a newline, in lexical order.
        versions = voltagent._render_versions()
        for field, expected in (
            ("neutral", "3359c70cc34402c684c57e72daa68a07f46ca08917244bcc1d675cfca072c1d2"),
            ("pinned", "1f45b8e9752f847bc1eb45d98b5ec9855d3d60673735afd63b83ceb422e07ef2"),
        ):
            digest = hashlib.sha256()
            for name, profile in sorted(versions.items()):
                content = getattr(profile, field)
                self.assertNotEqual(content, profile.current)
                digest.update(name.encode() + b"\0" + hashlib.sha256(content).hexdigest().encode() + b"\n")
            self.assertEqual(digest.hexdigest(), expected)

    def test_full_pack_migrates_exact_neutral_and_pinned_files_without_restoring_servers(self):
        versions = voltagent._render_versions()
        for i, (name, profile) in enumerate(versions.items()):
            path = self.agents / name
            path.write_bytes(profile.neutral if i % 2 else profile.pinned)
            path.chmod(0o600)
        self.assertEqual(pack_status(self.agents).data["legacy"], PACK_AGENT_COUNT)
        with self.assertRaises(PackError):
            preview_install(self.agents, self.state)
        token, preview = preview_install(self.agents, self.state, action="update")
        self.assertEqual(preview.data["change_count"], PACK_AGENT_COUNT)
        for change in preview.data["changes"]:
            self.assertNotIn("[mcp_servers.", change["proposed_content"])
        result = apply_install(token, self.agents, self.state, action="update",
                               approval="approve:" + preview.data["approval_digest"])
        self.assertEqual(result.data["change_count"], PACK_AGENT_COUNT)
        self.assertEqual(pack_status(self.agents).data["legacy"], 0)
        for name, profile in versions.items():
            self.assertEqual((self.agents / name).read_bytes(), profile.current)

    def test_preview_apply_is_complete_one_time_and_detectable(self) -> None:
        token, preview = preview_install(self.agents, self.state, now=1_000)
        self.assertEqual(preview.data["change_count"], PACK_AGENT_COUNT)
        approval = "approve:" + str(preview.data["approval_digest"])
        applied = apply_install(token, self.agents, self.state, approval=approval, now=1_001)
        self.assertTrue(applied.ok)
        self.assertEqual(applied.data["change_count"], PACK_AGENT_COUNT)
        status = pack_status(self.agents)
        self.assertEqual(status.data["installed"], PACK_AGENT_COUNT)
        self.assertEqual(status.data["missing"], 0)
        with self.assertRaises(PackError):
            apply_install(token, self.agents, self.state, approval=approval, now=1_002)

    def test_mode_drift_is_never_managed_even_with_known_current_or_legacy_bytes(self):
        name, versions = next(iter(voltagent._render_versions().items()))
        target = self.agents / name
        for content, mode in ((versions.current, 0o664), (versions.neutral, 0o644),
                              (versions.pinned, 0o400), (versions.current, 0o1600)):
            with self.subTest(mode=oct(mode)):
                target.unlink(missing_ok=True)
                target.write_bytes(content)
                target.chmod(mode)
                status = pack_status(self.agents).data
                self.assertEqual((status["installed"], status["legacy"], status["drifted"]), (0, 0, 1))
                self.assertEqual(status["missing"], PACK_AGENT_COUNT - 1)
                for action in ("install", "update", "uninstall"):
                    with self.assertRaisesRegex(PackError, "0600"):
                        preview_install(self.agents, self.state, action=action)
                self.assertEqual(target.read_bytes(), content)
                self.assertEqual(stat.S_IMODE(target.stat().st_mode), mode)
        self.assertFalse((self.state / voltagent.PACK_PLANS_DIRECTORY).exists())

    def test_late_mode_change_blocks_every_action_including_no_op_and_uninstall(self):
        rendered = render_pack()
        for name, content in rendered.items():
            target = self.agents / name
            target.write_bytes(content)
            target.chmod(0o600)
        last = self.agents / sorted(rendered)[-1]
        for action in ("install", "update", "uninstall"):
            with self.subTest(action=action):
                last.chmod(0o600)
                token, preview = preview_install(self.agents, self.state, action=action)
                last.chmod(0o664)
                approval = "approve:" + preview.data["approval_digest"]
                with self.assertRaisesRegex(PackError, "0600"):
                    apply_install(token, self.agents, self.state, approval=approval, action=action)
                with self.assertRaisesRegex(PackError, "already used"):
                    apply_install(token, self.agents, self.state, approval=approval, action=action)
                self.assertEqual({p.name: p.read_bytes() for p in self.agents.glob("*.toml")}, rendered)
                self.assertEqual(stat.S_IMODE(last.stat().st_mode), 0o664)

    def test_mode_change_during_staging_keeps_legacy_bytes_and_cleans_temporary_files(self):
        name, versions = next(iter(voltagent._render_versions().items()))
        target = self.agents / name
        target.write_bytes(versions.pinned)
        target.chmod(0o600)
        token, preview = preview_install(self.agents, self.state, action="update")
        stage = voltagent._write_temporary

        def change_mode(descriptor, filename, content):
            temporary = stage(descriptor, filename, content)
            if filename == name:
                target.chmod(0o664)
            return temporary

        with mock.patch.object(voltagent, "_write_temporary", side_effect=change_mode):
            with self.assertRaisesRegex(PackError, "0600"):
                apply_install(token, self.agents, self.state, action="update",
                              approval="approve:" + preview.data["approval_digest"])
        self.assertEqual(target.read_bytes(), versions.pinned)
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o664)
        self.assertEqual(list(self.agents.glob("*.toml")), [target])
        self.assertEqual(list(self.agents.glob("*.tmp")), [])

    def test_legacy_plan_binds_both_manifest_hashes_even_for_formatting_changes(self):
        root = Path(self.temporary.name).resolve()
        repository, source = voltagent._repository_root(), voltagent._source_root()
        (root / ".codex-plugin").mkdir()
        for relative in ("plugin.json", ".codex-plugin/plugin.json"):
            shutil.copy2(repository / relative, root / relative)
        with mock.patch.object(voltagent, "_repository_root", return_value=root), \
                mock.patch.object(voltagent, "_source_root", return_value=source):
            for relative in ("plugin.json", ".codex-plugin/plugin.json"):
                with self.subTest(relative=relative):
                    path = root / relative
                    original = path.read_bytes()
                    token, preview = preview_install(self.agents, self.state)
                    self.assertEqual(preview.data["manifest_sha256"][relative], hashlib.sha256(original).hexdigest())
                    path.write_bytes(original + b"\n")
                    with self.assertRaisesRegex(PackError, "manifest"):
                        apply_install(token, self.agents, self.state,
                                      approval="approve:" + preview.data["approval_digest"])
                    self.assertEqual(list(self.agents.glob("*.toml")), [])
                    path.write_bytes(original)

    def test_rejects_wrong_approval_without_writing_profiles(self) -> None:
        token, _preview = preview_install(self.agents, self.state, now=1_000)
        with self.assertRaises(PackError):
            apply_install(token, self.agents, self.state, approval="approve:" + "0" * 64, now=1_001)
        self.assertEqual(list(self.agents.glob("laneorchestrator-voltagent-*.toml")), [])

    def test_refuses_symlinked_plan_state(self) -> None:
        outside = Path(self.temporary.name).resolve() / "outside"
        outside.mkdir(mode=0o700)
        (self.state / "voltagent-plans").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(PackError):
            preview_install(self.agents, self.state, now=1_000)

    def test_partial_or_colliding_installation_is_refused(self) -> None:
        name, content = next(iter(render_pack().items()))
        (self.agents / name).write_bytes(content)
        (self.agents / name).chmod(0o600)
        with self.assertRaisesRegex(PackError, "partial"):
            preview_install(self.agents, self.state, now=1_000)

    def test_exact_preview_refuses_content_drift_before_apply(self) -> None:
        token, preview = preview_install(self.agents, self.state, now=1_000)
        apply_install(
            token,
            self.agents,
            self.state,
            approval="approve:" + str(preview.data["approval_digest"]),
            now=1_001,
        )
        exact_token, exact_preview = preview_install(self.agents, self.state, now=1_002)
        name = next(iter(render_pack()))
        (self.agents / name).write_text("drift\n", encoding="utf-8")

        with self.assertRaisesRegex(PackError, "state changed after preview"):
            apply_install(
                exact_token,
                self.agents,
                self.state,
                approval="approve:" + str(exact_preview.data["approval_digest"]),
                now=1_003,
            )

    def test_consumed_install_plan_preserves_replay_diagnostic(self) -> None:
        token, preview = preview_install(self.agents, self.state, now=1_000)
        approval = "approve:" + str(preview.data["approval_digest"])
        apply_install(token, self.agents, self.state, approval=approval, now=1_001)

        with self.assertRaisesRegex(PackError, "already used"):
            apply_install(token, self.agents, self.state, approval=approval, now=1_002)
