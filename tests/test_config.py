from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path
from types import SimpleNamespace

from laneorchestrator import security
from laneorchestrator.config import (
    DEFAULT_ROLES,
    MAX_CONFIG_BYTES,
    ConfigError,
    load_config,
    parse_config_bytes,
    preview_config,
    serialize_config,
    validate_config_payload,
)
from laneorchestrator.security import SecurityError, read_regular_nofollow


FIXTURES = Path(__file__).parent / "fixtures" / "config"


class ConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.state_root = Path(self.temporary_directory.name)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def valid_payload(self) -> object:
        return json.loads((FIXTURES / "valid.json").read_text(encoding="utf-8"))

    def test_no_file_uses_codex_first_defaults(self) -> None:
        config = load_config(self.state_root)
        self.assertEqual(config.source, "defaults")
        self.assertEqual(config.roles, DEFAULT_ROLES)
        self.assertEqual(config.roles["router"].model, "gpt-6-astra")
        self.assertEqual(config.roles["small_task_executor"].model, "gpt-5.6-luna")
        self.assertEqual(config.roles["main_implementer"].model, "gpt-5.6-terra")
        self.assertEqual(config.roles["independent_reviewer"].model, "gpt-5.6-sol")

    def test_valid_file_round_trips_in_stable_utf8_json(self) -> None:
        self.state_root.joinpath("config.json").write_bytes((FIXTURES / "valid.json").read_bytes())
        self.state_root.joinpath("config.json").chmod(0o600)
        config = load_config(self.state_root)
        serialized = serialize_config(config)
        self.assertEqual(config.source, "file")
        self.assertTrue(serialized.endswith(b"\n"))
        self.assertFalse(serialized.endswith(b"\n\n"))
        self.assertEqual(serialized, serialize_config(config))
        self.assertEqual(json.loads(serialized), json.loads((FIXTURES / "valid.json").read_text(encoding="utf-8")))

    def test_control_roles_accept_model_preferences_without_changing_responsibilities(self):
        for role in DEFAULT_ROLES:
            for model in ("gpt-6-astra", "gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna"):
                payload = {"schema_version": 1, "roles": {role: {"model": model, "reasoning_effort": "medium"}}}
                self.assertEqual(validate_config_payload(payload).roles[role].model, model)

    def test_configuration_preview_exposes_actual_preferences_without_applying(self):
        # The managed state leaf needs an owned parent, including on Linux /tmp.
        state = self.state_root.resolve() / "state"
        _, preview = preview_config({"independent_reviewer.model": "gpt-6-astra"}, state, now=100)
        self.assertEqual(preview.data["proposed_values"]["independent_reviewer.model"], "gpt-6-astra")
        self.assertIn('"model":"gpt-6-astra"', preview.data["proposed_content"])
        self.assertFalse((state / "config.json").exists())

    def test_rejects_unknown_fields_and_unknown_roles(self) -> None:
        for payload in (
            json.loads((FIXTURES / "unknown-field.json").read_text(encoding="utf-8")),
            {"schema_version": 1, "roles": {"not_a_role": {"model": "gpt-5.6-terra", "reasoning_effort": "high"}}},
            {"schema_version": 1, "roles": {"router": {"model": "gpt-5.6-terra", "reasoning_effort": "high", "extra": True}}},
        ):
            with self.assertRaises(ConfigError):
                validate_config_payload(payload)

    def test_rejects_duplicate_keys_before_mapping_conversion(self) -> None:
        with self.assertRaises(ConfigError):
            parse_config_bytes(b'{"schema_version": 1, "schema_version": 1, "roles": {}}')
        with self.assertRaises(ConfigError):
            parse_config_bytes(b'{"schema_version": 1, "roles": {"router": {"model": "a", "reasoning_effort": "high"}, "router": {"model": "b", "reasoning_effort": "high"}}}')
        with self.assertRaises(ConfigError):
            parse_config_bytes(b'{"schema_version": 1, "roles": {"router": {"model": "a", "model": "b", "reasoning_effort": "high"}}}')

    def test_deeply_nested_json_is_a_domain_failure_not_recursion_error(self) -> None:
        nested = (b"[" * 1200) + b"0" + (b"]" * 1200)
        with self.assertRaisesRegex(ConfigError, "nesting"):
            parse_config_bytes(nested)

    def test_rejects_every_secret_key_at_any_depth(self) -> None:
        payload = self.valid_payload()
        for key in ("api_key", "token", "password", "secret"):
            candidate = json.loads(json.dumps(payload))
            candidate["roles"]["router"]["metadata"] = {"nested": {key: "never"}}
            with self.assertRaises(ConfigError, msg=key):
                validate_config_payload(candidate)
        with self.assertRaises(ConfigError):
            validate_config_payload(json.loads((FIXTURES / "secret-key.json").read_text(encoding="utf-8")))

    def test_rejects_invalid_types_schema_model_effort_and_text_bounds(self) -> None:
        candidates = [
            None,
            [],
            {"schema_version": 3, "roles": {}},
            {"schema_version": 1.0, "roles": {}},
            {"schema_version": True, "roles": {}},
            {"schema_version": 1, "roles": []},
            {"schema_version": 1, "roles": {"router": []}},
            {"schema_version": 1, "roles": {"router": {"model": "GPT-5.6-terra", "reasoning_effort": "high"}}},
            {"schema_version": 1, "roles": {"router": {"model": "gpt-5.6-terra", "reasoning_effort": "highest"}}},
            {"schema_version": 1, "roles": {"router": {"model": "gpt-5.6-terra\n", "reasoning_effort": "high"}}},
            {"schema_version": 1, "roles": {"router": {"model": "a" * 257, "reasoning_effort": "high"}}},
        ]
        for payload in candidates:
            with self.assertRaises(ConfigError):
                validate_config_payload(payload)

    def test_present_invalid_config_fails_closed(self) -> None:
        self.state_root.joinpath("config.json").write_text("{not json", encoding="utf-8")
        self.state_root.joinpath("config.json").chmod(0o600)
        with self.assertRaisesRegex(ConfigError, "valid JSON"):
            load_config(self.state_root)

    @unittest.skipUnless(os.name == "posix", "POSIX file mode and link fixtures")
    def test_read_only_configuration_refuses_non_private_or_linked_inputs(self):
        root = self.state_root.resolve()
        state = root / "laneorchestrator"
        state.mkdir(mode=0o700)
        config = state / "config.json"
        content = b'{"schema_version":2,"roles":{},"preset":"manual"}'
        config.write_bytes(content)
        config.chmod(0o600)
        self.assertEqual(load_config(state).preset, "manual")
        for mode in (0o644, 0o666, 0o400, 0o1600):
            with self.subTest(mode=oct(mode)):
                config.chmod(mode)
                with self.assertRaises(ConfigError):
                    load_config(state)
        config.chmod(0o600)
        os.link(config, root / "second-link")
        with self.assertRaises(ConfigError):
            load_config(state)
        (root / "second-link").unlink()
        state.chmod(0o755)
        with self.assertRaises(ConfigError):
            load_config(state)
        state.chmod(0o700)
        link = root / "redirect"
        link.symlink_to(state, target_is_directory=True)
        other = root / "linked-home"
        other.symlink_to(root, target_is_directory=True)
        for candidate in (link, other / state.name, other / "absent", root / "missing" / ".." / state.name):
            with self.subTest(path=candidate), self.assertRaises(ConfigError):
                load_config(candidate)
        self.assertEqual(config.read_bytes(), content)
        self.assertEqual(list(state.iterdir()), [config])

    def test_absent_state_or_config_returns_defaults_without_creating_anything(self):
        root = self.state_root.resolve()
        self.assertEqual(load_config(root / "missing" / "laneorchestrator").source, "defaults")
        self.assertEqual(list(root.iterdir()), [])
        self.assertEqual(load_config(root).source, "defaults")
        self.assertEqual(list(root.iterdir()), [])

    def test_portable_reader_rejects_reparse_points_and_rechecks_parent_identity(self):
        root = self.state_root.resolve()
        state = root / "state"
        state.mkdir(mode=0o700)
        config = state / "config.json"
        config.write_bytes((FIXTURES / "valid.json").read_bytes())
        config.chmod(0o600)
        original_lstat = Path.lstat

        def reparse(path):
            if path == state:
                return SimpleNamespace(st_mode=original_lstat(path).st_mode, st_file_attributes=0x400)
            return original_lstat(path)

        with mock.patch.object(security, "_read_dir_fd_supported", return_value=False):
            self.assertEqual(load_config(state).source, "file")
            with mock.patch.object(Path, "lstat", reparse):
                with self.assertRaises(ConfigError):
                    load_config(state)
            original = security.read_checked_child

            def replace_directory(*args, **kwargs):
                data = original(*args, **kwargs)
                state.rename(root / "previous")
                state.mkdir(mode=0o700)
                return data

            with mock.patch("laneorchestrator.config.read_checked_child", side_effect=replace_directory):
                with self.assertRaises(ConfigError):
                    load_config(state)

    @unittest.skipUnless(os.name == "posix", "POSIX file mode and link fixtures")
    def test_writable_ancestor_and_permission_change_during_read_are_rejected(self):
        root = self.state_root.resolve()
        ancestor = root / "public"
        state = ancestor / "private"
        state.mkdir(parents=True, mode=0o700)
        config = state / "config.json"
        config.write_bytes((FIXTURES / "valid.json").read_bytes())
        config.chmod(0o600)
        ancestor.chmod(0o777)
        with self.assertRaises(ConfigError):
            load_config(state)
        ancestor.chmod(0o700)
        read = os.read

        def change_permissions(*args, **kwargs):
            data = read(*args, **kwargs)
            config.chmod(0o666)
            return data

        with mock.patch.object(os, "read", side_effect=change_permissions):
            with self.assertRaises(ConfigError):
                load_config(state)
        self.assertEqual(config.stat().st_mode & 0o777, 0o666)

    @unittest.skipUnless(sys.platform == "darwin", "macOS system temporary paths")
    def test_only_the_fixed_macos_temporary_alias_is_accepted(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as temporary:
            state = Path(temporary)
            path = state / "config.json"
            path.write_bytes((FIXTURES / "valid.json").read_bytes())
            path.chmod(0o600)
            self.assertEqual(load_config(state).source, "file")
            self.assertEqual(load_config(state), load_config(state.resolve()))
            redirected = self.state_root / "tmp"
            redirected.symlink_to(state, target_is_directory=True)
            with self.assertRaises(ConfigError):
                load_config(redirected)

    def test_duplicate_and_unknown_fields_are_never_echoed_to_the_terminal_or_json(self):
        root = self.state_root.resolve()
        marker = "PRIVATE_FIELD_MARKER"
        key = json.dumps(marker + "X" * 2000 + "\n")
        content = ("{" + key + ":0," + key + ":1}").encode()
        with self.assertRaises(ConfigError) as raised:
            parse_config_bytes(content)
        self.assertEqual(str(raised.exception), "duplicate JSON object key")
        with self.assertRaises(security.DuplicateJSONKeyError) as duplicate:
            security.parse_json_object(content.decode())
        self.assertEqual(str(duplicate.exception), "duplicate JSON key")
        for payload in ({"schema_version": 1, "roles": {}, marker: 1},
                        {"schema_version": 1, "roles": {marker: {}}},
                        {"schema_version": 1, "roles": {"router": {marker: 1}}}):
            with self.assertRaises(ConfigError) as error:
                validate_config_payload(payload)
            self.assertNotIn(marker, str(error.exception))
        session = root / "session.json"
        session.write_bytes(content)
        for fmt in ([], ["--json"]):
            with self.subTest(fmt=fmt):
                result = subprocess.run(
                    [sys.executable, "-B", "-m", "laneorchestrator", "orchestrate",
                     "--objective", "Inspect files", "--v3", "--session", str(session), *fmt],
                    env=dict(os.environ, CODEX_HOME=str(root), HOME=str(root), PATH=""),
                    cwd=FIXTURES.parents[2], text=True, capture_output=True, timeout=10,
                )
                self.assertEqual(result.returncode, 1)
                self.assertIn("duplicate JSON object key", result.stdout)
                self.assertNotIn(marker, result.stdout + result.stderr)
                self.assertLess(len(result.stdout + result.stderr), 500)
                if fmt:
                    self.assertEqual(json.loads(result.stdout)["errors"][0]["code"], "CONFIG_INVALID")

    @unittest.skipUnless(hasattr(os, "O_NOFOLLOW"), "O_NOFOLLOW unavailable")
    def test_present_linked_config_fails_closed(self) -> None:
        outside = self.state_root / "outside.json"
        outside.write_bytes((FIXTURES / "valid.json").read_bytes())
        self.state_root.joinpath("config.json").symlink_to(outside)
        with self.assertRaises(ConfigError):
            load_config(self.state_root)

    @unittest.skipUnless(hasattr(os, "O_NOFOLLOW"), "O_NOFOLLOW unavailable")
    def test_read_regular_nofollow_rejects_links_non_regular_files_and_oversize(self) -> None:
        content = self.state_root / "content.json"
        content.write_bytes(b"{}")
        link = self.state_root / "link.json"
        link.symlink_to(content)
        with self.assertRaises(SecurityError):
            read_regular_nofollow(link, MAX_CONFIG_BYTES)
        with self.assertRaises(SecurityError):
            read_regular_nofollow(self.state_root, MAX_CONFIG_BYTES)
        with self.assertRaises(SecurityError):
            read_regular_nofollow(content, 1)

    @unittest.skipUnless(hasattr(os, "O_NOFOLLOW"), "O_NOFOLLOW unavailable")
    def test_read_regular_nofollow_fails_closed_without_platform_support(self) -> None:
        content = self.state_root / "content.json"
        content.write_bytes(b"{}")
        patcher = mock.patch.object(os, "O_NOFOLLOW", os.O_NOFOLLOW)
        patcher.start()
        try:
            del os.O_NOFOLLOW
            with self.assertRaises(SecurityError):
                read_regular_nofollow(content, MAX_CONFIG_BYTES)
        finally:
            patcher.stop()


if __name__ == "__main__":
    unittest.main()
