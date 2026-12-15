"""Exercise the actual CLI envelope and local accounting without model calls."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from laneorchestrator.cli import main
from tests.test_routing_v3 import MODELS, SESSION, PACKETS


class CLIV3Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        env = patch.dict(os.environ, {"CODEX_HOME": str(self.home)})
        env.start()
        self.addCleanup(env.stop)
        self.models = self.save("models", MODELS)
        self.session = self.save("session", SESSION)
        self.packets = self.save("packets", PACKETS)
        self.host = ["--host-models", self.models, "--session", self.session]
        self.scope = ["orchestrate", "--v3", "--known-area", "--acceptance-criteria",
                      "--risk-assessment", "normal", "--objective"]

    def save(self, name, value):
        path = self.home / (name + ".json")
        path.write_text(json.dumps(value))
        return str(path)

    def cli(self, *args, status=0):
        stream = io.StringIO()
        with redirect_stdout(stream):
            rc = main([*args, "--json"])
        payload = json.loads(stream.getvalue())
        self.assertEqual(rc, status, payload["errors"])
        self.assertEqual(payload["schema_version"], 1)
        return payload["data"]

    def test_policy_and_backward_compatibility(self):
        self.assertEqual(self.cli("orchestrate", "--objective", "question")["route_card"]["schema_version"], 2)
        self.assertEqual(self.cli("policy")["schema_version"], 2)
        payload = self.cli("policy", "--host-models", self.models)
        self.assertEqual(payload["schema_version"], 3)
        self.assertIn("persistent", payload["catalogue"]["gpt-6.3-astra"]["modes"])
        self.assertFalse(payload["runtime_observed"])
        self.assertEqual(self.cli(*self.scope, "Fix heading")["route_card"]["execution"]["path"], "direct")
        self.cli("orchestrate", "--objective", "unknown", "--v3", "--legacy", status=2)
        self.cli("usage", "status", "--task", "a", "--max-calls", "1", status=2)

    def test_select_reserves_exact_assignment_and_stops_replay_and_drift(self):
        plan = self.cli(*self.scope, "Apply filters", *self.host, "--assignments", self.packets)
        self.assertEqual(plan["route_card"]["execution"]["path"], "parallel")
        card = self.save("card", dict(command="orchestrate", ok=True, data=plan, schema_version=1))
        common = ["select", "--card", card, "--assignment", "api", *self.host, "--task", "sample"]
        request = self.save("req", dict(launch_id="a", limits={"max_calls": 1}))
        data = self.cli(*common, "--request", request)
        self.assertEqual(data["spawn_settings"]["model"], "gpt-6.2-sol")
        self.assertEqual(data["spawn_settings"]["reasoning_effort"], "medium")
        self.assertEqual(data["spawn_settings"]["agent_type"], PACKETS[0]["agent"])
        self.assertFalse(data["runtime_observed"])
        retry = self.cli(*common, "--request", request, status=1)
        self.assertNotIn("spawn_settings", retry)
        self.assertIn("duplicate_launch", retry["stop_reasons"])
        self.cli(*common, "--request", request, "--user-override", status=2)
        self.save("session", dict(SESSION, session_id="other"))
        self.cli(*common, "--request", request, status=2)
        self.assertEqual(self.cli("usage", "status", "--task", "sample")["calls"], 1)

    def test_review_needs_a_reserved_slot_and_verified_final_diff(self):
        card = self.save("card", self.cli(*self.scope, "Fix payment retries", *self.host)["route_card"])
        common = ["select", "--card", card, *self.host, "--task", "sample", "--assignment"]
        def select(who, req, status=0):
            return self.cli(*common, who, "--request", self.save("req", req), status=status)
        self.assertFalse(select("owner", {}, 1)["allowed"])
        init = select("owner", {"holds": {"review": {"calls": 1}}, "limits": {"max_calls": 1}})
        self.assertTrue(init["allowed"])
        self.assertNotIn("spawn_settings", init)
        select("review", dict(launch_id="r"), 2)
        select("review", dict(launch_id="r", diff_id="f"*64, verification_complete=True))
        self.cli("usage", "settle", "--task", "sample",
                 "--request", self.save("settle", dict(launch_id="r", status="completed")))
        proof = dict(diff_id="f"*64, checks_passed=True, scope_ok=True, blockers=False,
                     review=dict(launch_id="r", verdict="pass", diff_id="f"*64, independent=True))
        def outcome(evidence):
            return self.cli("usage", "outcome", "--task", "sample", "--card", card,
                            "--request", self.save("proof", evidence))
        self.assertEqual(outcome(proof)["outcome"], "accepted")
        self.assertEqual(outcome(dict(proof, diff_id="b"*64))["outcome"], "awaiting_review")
        self.assertEqual(outcome(dict(proof, checks_passed=False))["outcome"], "failed")
        self.assertEqual(outcome(dict(proof, review=None))["outcome"], "awaiting_review")

    def test_raw_cli_catalogues_are_reduced_before_output(self):
        raw = {"models": [dict(visibility="list", slug="gpt-6.2-sol", base_instructions="sensitive"*10000,
                               supported_reasoning_levels=[dict(effort="medium")])]}
        path = self.save("raw", raw)
        policy = self.cli("policy", "--host-models", path)
        self.assertNotIn("sensitive", json.dumps(policy))
        self.assertEqual(list(policy["catalogue"]), ["gpt-6.2-sol"])

    def test_zero_budget_never_generates_settings(self):
        card = self.save("c", self.cli(*self.scope, "Apply filters", *self.host,
                                        "--assignments", self.packets)["route_card"])
        result = self.cli("select", *self.host, "--task", "sample", "--assignment", "ui",
                          "--card", card, "--request", self.save("request", dict(launch_id="new",
                          limits={"max_tokens": 0}, estimate={"tokens": 30})), status=1)
        self.assertIn("tokens_limit", result["stop_reasons"])
        self.assertNotIn("spawn_settings", result)
