"""Task accounting uses local receipts and synthetic host evidence only."""
from contextlib import redirect_stdout
from contextlib import closing
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import textwrap
import unittest
from unittest.mock import patch

from laneorchestrator.cli import main
from laneorchestrator.dispatch import admit, outcome
from laneorchestrator.ledger import operate
from laneorchestrator.usage import estimate_microcredits, forecast
from laneorchestrator.workflow import plan
from tests.test_routing_v3 import CFG, FACTS, MODELS, SESSION


SETTINGS = {"model": "model-a", "effort": "high"}
COUNTS = dict(input_tokens=10, cached_input_tokens=6, output_tokens=4,
              reasoning_tokens=3, microcredits=9, tool_ms=17)
GROUP = dict(task_type="code", scope="small", role="python", model="m",
             effort="high", host_version="1", service_tier="standard", context_size="short")
PROOF = dict(diff_id="a"*64, checks_passed=True, scope_ok=True, blockers=False)


@unittest.skipUnless(os.name == "posix", "POSIX private state")
class TaskAccountingTests(unittest.TestCase):
    def setUp(self):
        private = tempfile.TemporaryDirectory()
        self.addCleanup(private.cleanup)
        self.root = Path(private.name).resolve() / "state"
        clock = patch("laneorchestrator.ledger._now", return_value=1000)
        self.now = clock.start()
        self.addCleanup(clock.stop)

    def op(self, operation, **data):
        return operate(self.root, "task", operation, data)

    def reserve(self, launch, stage="worker", **data):
        data.setdefault("assignment", launch)
        data.setdefault("requested", SESSION["active"] if stage == "coordinator" else SETTINGS)
        return self.op("reserve", launch_id=launch, stage=stage, **data)

    def summary(self, *options, as_json=True, code=0):
        with patch.dict(os.environ, {"CODEX_HOME": str(self.root.parent)}):
            stream = io.StringIO()
            with redirect_stdout(stream):
                args = ["usage", "status", "--brief", "--task", "task", *options]
                self.assertEqual(main(args + (["--json"] if as_json else [])), code, stream.getvalue())
        return json.loads(stream.getvalue())["data"] if as_json else stream.getvalue()

    def owner_card(self, **options):
        session = dict(SESSION, task="task")
        card = plan(FACTS, session, MODELS, [], CFG)
        return card, admit(self.root, "task", card, "owner", options, session, MODELS, CFG)

    def test_zero_controlled_calls_do_not_report_free_owner_work(self):
        card, ready = self.owner_card(limits=dict(max_tokens=1, max_microcredits=1))
        self.assertTrue(ready["allowed"])
        result = outcome(self.root, "task", card, PROOF)
        self.assertEqual(result["outcome"], "accepted")
        self.assertEqual(result["accounting_scope"], "controlled_launches")
        self.assertEqual(result["calls"], 0)
        self.assertEqual(result["recorded_final"], dict(tokens=None, microcredits=None))
        self.assertEqual(result["workflow_usage"], dict(tokens=None, microcredits=None, elapsed_ms=None))

    def test_covered_owner_cannot_contradict_locked_settings_or_host(self):
        for index, changes in enumerate((dict(requested=SETTINGS), dict(host_fingerprint="b" * 64),
                                         dict(card_id="a" * 64))):
            self.root = self.root.with_name("conflict" + str(index))
            self.reserve("lead", "coordinator", limits=dict(require_coordinator=True), **changes)
            card, ready = self.owner_card()
            self.assertFalse(ready["allowed"])
            self.assertIn("coordinator_settings_conflict" if index == 0 else "coordinator_scope_conflict",
                          ready["stop_reasons"])
            self.op("settle", launch_id="lead", status="completed", usage=COUNTS)
            result = outcome(self.root, "task", card, PROOF)
            self.assertEqual(result["outcome"], "blocked")
            self.assertEqual(result["recorded_final"]["tokens"], 14)
            self.assertIsNone(result["workflow_usage"]["tokens"])

    def test_held_verification_cannot_produce_whole_workflow_usage(self):
        self.reserve("lead", "coordinator", limits=dict(require_coordinator=True),
                     holds={"verification": {"calls": 1}})
        card, ready = self.owner_card()
        self.assertTrue(ready["allowed"])
        self.op("settle", launch_id="lead", status="completed", usage=COUNTS)
        result = outcome(self.root, "task", card, PROOF)
        self.assertEqual(result["outcome"], "unfinished")
        self.assertEqual(result["recorded_final"]["tokens"], 14)
        self.assertIsNone(result["workflow_usage"]["tokens"])

    def test_later_coordinator_cannot_borrow_an_earlier_authorisation(self):
        for i, changes in enumerate(({}, dict(requested=SETTINGS), dict(host_fingerprint="d"*64))):
            self.root = self.root.with_name("new-owner" + str(i))
            self.reserve("original", "coordinator", limits=dict(require_coordinator=True))
            card, ready = self.owner_card()
            self.assertTrue(ready["allowed"])
            self.op("settle", launch_id="original", status="completed", usage=COUNTS)
            self.reserve("next", "coordinator", card_id=card["card_id"], **changes)
            self.op("settle", launch_id="next", status="completed", usage=COUNTS)
            result = outcome(self.root, "task", card, PROOF)
            self.assertEqual(result["outcome"], "blocked")
            self.assertTrue(result["owner_preflight_missing"])
            self.assertEqual(result["coordinator_conflict"], bool(changes))
            self.assertIsNone(result["workflow_usage"]["tokens"])
            self.assertEqual(result["recorded_final"]["tokens"], 28)

    def test_owner_coverage_needs_a_coordinator_before_work_and_after_reopening(self):
        limits = dict(require_coordinator=True, max_tokens=100)
        self.assertTrue(self.op("init", limits=limits)["allowed"])
        card, refused = self.owner_card()
        self.assertIn("coordinator_required", refused["stop_reasons"])
        self.assertEqual(outcome(self.root, "task", card, PROOF)["outcome"], "blocked")
        self.assertIn("coordinator_required", self.reserve("a", estimate=dict(tokens=1))["stop_reasons"])
        self.assertFalse(self.op("finish", complete=True)["allowed"])
        for flag in (0, 1, "true", None, []):
            with self.assertRaises(ValueError):
                self.op("init", limits=dict(limits, require_coordinator=flag))
        with self.assertRaisesRegex(ValueError, "fixed"):
            self.op("init", limits={"max_tokens": 100})
        short = self.reserve("a", "coordinator", estimate=dict(tokens=101))
        self.assertIn("tokens_limit", short["stop_reasons"])
        self.assertTrue(self.reserve("a", "coordinator", estimate=dict(tokens=10))["allowed"])
        self.assertTrue(self.owner_card()[1]["allowed"])
        with self.assertRaisesRegex(ValueError, "fixed"):
            self.op("init", limits=dict(limits, require_coordinator=False))
        self.op("settle", launch_id="a", status="completed", usage=COUNTS)
        self.assertEqual(outcome(self.root, "task", card, PROOF)["workflow_usage"]["tokens"], 14)
        self.assertIn("coordinator_required", self.owner_card()[1]["stop_reasons"])
        self.assertIn("coordinator_required", self.reserve("worker", estimate=dict(tokens=1))["stop_reasons"])
        self.assertTrue(self.reserve("b", "coordinator", estimate=dict(tokens=15))["allowed"])
        self.assertTrue(self.owner_card()[1]["allowed"])
        self.op("settle", launch_id="b", status="completed", usage=COUNTS)
        self.assertEqual(outcome(self.root, "task", card, PROOF)["workflow_usage"]["tokens"], 28)

    def test_owner_ledger_counts_coordinator_and_verification_once_across_restart(self):
        self.root = self.root.parent / "laneorchestrator"
        limits = dict(require_coordinator=True, max_tokens=30, max_microcredits=18)
        self.assertTrue(self.reserve("lead", "coordinator", limits=limits,
                                    estimate=dict(tokens=16, microcredits=9))["allowed"])
        card, preflight = self.owner_card()
        self.assertTrue(preflight["allowed"])
        self.assertEqual(self.summary()["accounting_scope"], "includes_coordinator")
        self.assertIn("includes coordinator", self.summary(as_json=False))
        self.now.return_value = 1100
        self.assertFalse(self.reserve("check", "verification", estimate=dict(tokens=15, microcredits=9))["allowed"])
        self.assertTrue(self.reserve("check", "verification", estimate=dict(tokens=14, microcredits=9))["allowed"])
        self.now.return_value = 1200
        self.op("settle", launch_id="check", status="completed", usage=COUNTS)
        self.assertEqual(outcome(self.root, "task", card, PROOF)["outcome"], "blocked")
        self.now.return_value = 1400
        self.op("settle", launch_id="lead", status="completed", usage=COUNTS)
        self.op("reconcile", launch_id="lead", status="completed", usage=COUNTS)
        result = outcome(self.root, "task", card, PROOF)
        self.assertEqual(result["outcome"], "accepted")
        self.assertEqual(result["calls"], 2)
        self.assertEqual(result["workflow_usage"], dict(tokens=28, microcredits=18, elapsed_ms=400))
        self.assertEqual(result["recorded_final"], dict(tokens=28, microcredits=18))
        self.assertEqual(result["available"]["tokens"], 2)
        self.assertEqual(self.op("status")["accounting"]["by_stage"]["coordinator"]["calls"], 1)
        self.assertTrue(self.op("finish", complete=True, retain=True)["allowed"])
        self.assertEqual(outcome(self.root, "task", card, PROOF)["workflow_usage"], result["workflow_usage"])

    def test_unknown_owner_counters_and_partial_overrun_stay_visible(self):
        limits = dict(require_coordinator=True, max_tokens=10)
        self.assertTrue(self.reserve("owner", "coordinator", limits=limits, estimate=dict(tokens=10))["allowed"])
        card, _ = self.owner_card()
        self.op("settle", launch_id="owner", status="completed", usage=dict(cached_input_tokens=13))
        result = outcome(self.root, "task", card, PROOF)
        self.assertEqual(result["outcome"], "blocked")
        self.assertEqual(result["over_budget"], ["tokens"])
        self.assertIsNone(result["workflow_usage"]["tokens"])
        self.assertFalse(self.op("finish", complete=True)["allowed"])
        self.op("reconcile", launch_id="owner", status="completed", usage=dict(COUNTS, input_tokens=14,
                cached_input_tokens=13, reasoning_included=False))
        result = outcome(self.root, "task", card, PROOF)
        self.assertEqual(result["outcome"], "blocked")
        self.assertEqual(result["workflow_usage"]["tokens"], 21)

    def test_parent_totals_including_children_do_not_become_a_workflow_total(self):
        self.reserve("lead", "coordinator", limits=dict(require_coordinator=True))
        card, _ = self.owner_card()
        self.reserve("check", "verification")
        self.op("settle", launch_id="check", status="completed", usage=COUNTS)
        self.op("settle", launch_id="lead", status="completed", usage=COUNTS, aggregate=True)
        result = outcome(self.root, "task", card, PROOF)
        self.assertEqual(result["observed"], dict(tokens=14, microcredits=9))
        self.assertIsNone(result["workflow_usage"]["tokens"])
        self.assertIsNone(result["workflow_usage"]["microcredits"])

    def test_unconfirmed_coordinator_cannot_admit_child_or_owner(self):
        self.reserve("lead", "coordinator", limits=dict(require_coordinator=True))
        self.op("reconcile", launch_id="lead", status="unresolved")
        self.assertIn("unresolved_launch", self.owner_card()[1]["stop_reasons"])
        self.assertFalse(self.reserve("child")["allowed"])
        self.op("reconcile", launch_id="lead", status="cancelled", usage=COUNTS)
        self.assertFalse(self.owner_card()[1]["allowed"])

    def test_v063_receipt_keeps_limits_and_cannot_claim_owner_coverage(self):
        self.op("init", limits=dict(max_calls=2))
        with closing(sqlite3.connect(next(self.root.rglob("*.sqlite3")))) as db, db:
            policy = json.loads(db.execute("SELECT settings FROM policy").fetchone()[0])
            del policy["limits"]["require_coordinator"]
            db.execute("UPDATE policy SET settings=?", (json.dumps(policy),))
        self.assertTrue(self.reserve("a", limits=dict(max_calls=2))["allowed"])
        with self.assertRaisesRegex(ValueError, "fixed"):
            self.op("init", limits=dict(max_calls=2, require_coordinator=True))
        row = self.op("status")
        self.assertEqual(row["accounting_scope"], "controlled_launches")
        self.assertEqual(row["available"]["calls"], 1)

    def test_coordinator_can_reopen_checks_but_cannot_race_a_child(self):
        self.reserve("lead", "coordinator", limits=dict(require_coordinator=True),
                     holds=dict(verification=dict(calls=1)))
        self.assertTrue(self.owner_card()[1]["allowed"])
        self.assertTrue(self.reserve("check", "verification")["allowed"])
        with self.assertRaisesRegex(ValueError, "idle"):
            self.owner_card(reopen_checks=True)
        self.op("settle", launch_id="check", status="completed", usage=COUNTS)
        card, again = self.owner_card(reopen_checks=True)
        self.assertTrue(again["allowed"])
        self.assertEqual(again["remaining_holds"]["verification"]["calls"], 1)
        self.assertTrue(again["launches"][1]["invalidated"])
        self.assertTrue(self.reserve("recheck", "verification")["allowed"])
        for launch in ("recheck", "lead"):
            self.op("settle", launch_id=launch, status="completed", usage=COUNTS)
        result = outcome(self.root, "task", card, PROOF)
        self.assertEqual(result["outcome"], "accepted")
        self.assertEqual(result["workflow_usage"]["tokens"], 42)

    def test_owner_ending_before_child_requires_recovery_and_cannot_infer_a_total(self):
        self.reserve("lead", "coordinator", limits=dict(require_coordinator=True))
        card, _ = self.owner_card()
        self.reserve("check", "verification")
        for launch in ("lead", "check"):
            self.op("settle", launch_id=launch, status="completed", usage=COUNTS)
        self.op("reconcile", launch_id="lead", status="completed", usage=COUNTS)
        result = outcome(self.root, "task", card, PROOF)
        self.assertTrue(result["coordinator_recovery_required"])
        self.assertEqual(result["outcome"], "blocked")
        self.assertIn("coordinator_ended_early", self.op("finish", complete=True)["stop_reasons"])
        self.assertTrue(self.reserve("resume", "coordinator")["allowed"])
        self.assertTrue(self.owner_card(reopen_checks=True)[1]["allowed"])
        self.op("settle", launch_id="resume", status="completed", usage=COUNTS)
        result = outcome(self.root, "task", card, PROOF)
        self.assertEqual(result["outcome"], "accepted")
        self.assertFalse(result["coordinator_recovery_required"])
        self.assertTrue(result["coordinator_gap"])
        self.assertEqual(result["recorded_final"]["tokens"], 42)
        self.assertIsNone(result["workflow_usage"]["tokens"])

    def test_cancelled_parent_cannot_leave_stale_owner_clearance_after_retry(self):
        self.reserve("lead", "coordinator", limits=dict(require_coordinator=True))
        card, _ = self.owner_card()
        self.op("settle", launch_id="lead", status="cancelled", usage=COUNTS)
        self.reserve("retry", "coordinator", assignment="lead")
        self.op("settle", launch_id="retry", status="completed", usage=COUNTS)
        result = outcome(self.root, "task", card, PROOF)
        self.assertEqual(result["outcome"], "blocked")
        self.assertTrue(result["owner_preflight_missing"])
        self.assertEqual(result["recorded_final"]["tokens"], 28)

    def test_brief_status_respects_host_ceiling_holds_and_child_capacity(self):
        self.root = self.root.parent / "laneorchestrator"
        self.op("init", limits=dict(max_calls=8, max_tokens=100), launch_limit=4,
                holds=dict(review=dict(calls=1, tokens=30)))
        self.reserve("private-parent", "coordinator", estimate=dict(tokens=10))
        self.reserve("private-job", agent="sensitive-name", estimate=dict(tokens=20))
        first = self.op("status")
        brief = self.summary()
        self.assertEqual(brief["available"], dict(calls=1, tokens=40, microcredits=None))
        self.assertEqual(brief["active_children"], 1)
        self.assertEqual(brief["free_slots"], 1)
        self.assertEqual(brief["launch_limit"], 4)
        self.assertEqual(brief["remaining_holds"], first["remaining_holds"])
        self.assertEqual(brief["issues"], {"confirm_dispatch": 2})
        self.assertNotIn("allowed", brief)
        self.assertEqual(first, self.op("status"))
        self.assertNotIn("launches", brief)
        self.assertLess(len(json.dumps(brief)), len(json.dumps(first)) // 3)
        text = self.summary(as_json=False)
        self.assertIn("review", text)
        self.assertIn("no launch authority", text)
        for name in ("private-parent", "private-job", "sensitive-name", "model-a"):
            self.assertNotIn(name, text + json.dumps(brief))

    def test_brief_status_distinguishes_missing_counters_from_zero_and_uncapped(self):
        self.root = self.root.parent / "laneorchestrator"
        self.reserve("one", limits=dict(max_tokens=50), estimate=dict(tokens=10))
        self.op("settle", launch_id="one", status="completed")
        brief = self.summary()
        self.assertIsNone(brief["final"]["tokens"])
        self.assertIn("tokens_usage_unknown", brief["issues"])
        self.assertIn("tokens unknown", self.summary(as_json=False))
        self.assertIn("microcredits uncapped", self.summary(as_json=False))
        self.op("reconcile", launch_id="one", status="completed",
                usage=dict(input_tokens=0, output_tokens=0, cached_input_tokens=0))
        self.assertEqual(self.summary()["final"], dict(tokens=0, microcredits=None))
        self.assertEqual(self.summary()["available"]["tokens"], 50)
        self.assertIn("tokens 0", self.summary(as_json=False))

    def test_brief_status_exposes_reserved_checks_and_conflicts_without_granting_permission(self):
        self.root = self.root.parent / "laneorchestrator"
        self.op("init", holds=dict(verification=dict(calls=0), review=dict(calls=1)))
        self.assertIn("verification", self.summary(as_json=False))
        self.reserve("inspect", "review", verification_complete=True)
        self.op("reconcile", launch_id="inspect", status="unresolved", mismatch=True)
        brief = self.summary()
        self.assertEqual(brief["active_checks"], 1)
        self.assertEqual(brief["free_slots"], 1)
        self.assertEqual(brief["remaining_holds"], {})
        self.assertIn("settings_mismatch", brief["issues"])
        self.assertIn("unresolved_launch", brief["issues"])
        self.assertIn("unresolved_launch", self.summary(as_json=False))
        self.assertIn("check_active", self.summary(as_json=False))
        self.assertFalse(self.reserve("other")["allowed"])

    def test_brief_status_keeps_failed_holds_debt_and_deadline_visible(self):
        self.root = self.root.parent / "laneorchestrator"
        self.reserve("check", "review", limits=dict(max_calls=1, max_retries=0,
                     max_tokens=15, deadline_ms=2000), critical_path_ms=500, estimate=dict(tokens=10),
                     holds=dict(review=dict(calls=1, tokens=10)))
        self.op("settle", launch_id="check", status="failed", usage=COUNTS)
        self.now.return_value = 3000
        brief = self.summary()
        self.assertEqual(brief["available"]["tokens"], -9)
        self.assertEqual(brief["deadline_remaining_ms"], -1000)
        self.assertIn("review_retry_limit", brief["issues"])
        self.assertIn("deadline", brief["issues"])
        self.assertIn("review_retry_limit", self.summary(as_json=False))

    def test_brief_status_does_not_count_cached_or_reasoning_tokens_twice(self):
        self.root = self.root.parent / "laneorchestrator"
        self.reserve("one")
        self.op("settle", launch_id="one", status="completed", usage=COUNTS)
        self.reserve("two")
        self.op("settle", launch_id="two", status="completed", usage=dict(COUNTS, reasoning_included=False))
        self.op("finish", complete=True, retain=True)
        brief = self.summary()
        self.assertEqual(brief["final"]["tokens"], 31)
        self.assertEqual(brief["uncached_input_tokens"], 8)
        self.assertEqual(brief["counted_output_tokens"], 11)
        self.assertTrue(brief["closed"])
        self.assertIn("closed", self.summary(as_json=False))

    def test_brief_status_never_initialises_or_mutates_a_ledger(self):
        self.root = self.root.parent / "laneorchestrator"
        self.summary(code=2)
        self.summary("--request", "absent", code=2)
        with patch.dict(os.environ, {"CODEX_HOME": str(self.root.parent)}):
            for op in ("init", "reserve", "finish", "forecast", "reconcile", "settle", "estimate", "outcome"):
                with self.subTest(op=op), redirect_stdout(io.StringIO()):
                    self.assertEqual(main(["usage", op, "--task", "task", "--brief"]), 2)
        self.assertFalse(self.root.exists())

    def test_brief_rejects_unadmitted_defaults_and_extra_options(self):
        self.root = self.root.parent / "laneorchestrator"
        first = self.op("init", limits=dict(max_calls=0), holds=dict(review=dict(calls=1)))
        self.assertFalse(first["allowed"])
        self.assertFalse(self.op("status")["policy_admitted"])
        self.assertEqual(self.summary(code=2), {})
        text = self.summary(as_json=False, code=2)
        self.assertIn("no admitted policy", text)
        self.assertNotIn("slots", text)
        self.assertTrue(self.op("init", holds=dict(review=dict(calls=0)))["allowed"])
        for flag in ("--request", "--card"):
            with self.subTest(flag=flag):
                self.assertEqual(self.summary(flag, "", code=2), {})
        self.assertIn("review (0 calls held)", self.summary(as_json=False))
        self.assertIn("review_outstanding", self.op("finish", complete=True,
                                                  verification_complete=True)["stop_reasons"])

    def test_brief_keeps_known_overrun_when_final_cost_is_unknown(self):
        self.root = self.root.parent / "laneorchestrator"
        self.reserve("one", limits=dict(max_tokens=10), estimate=dict(tokens=5))
        self.op("settle", launch_id="one", status="completed", usage=dict(input_tokens=12))
        brief = self.summary()
        self.assertIsNone(brief["final"]["tokens"])
        self.assertIsNone(brief["available"]["tokens"])
        self.assertIn("tokens_over_budget", brief["issues"])
        self.assertIn("tokens_usage_unknown", brief["issues"])
        self.assertIn("tokens_over_budget", self.summary(as_json=False))

    def test_partial_subsets_bound_overruns_without_double_counting_or_inventing_totals(self):
        directory = self.root.parent
        for index, (counters, minimum) in enumerate((
            (dict(cached_input_tokens=12), 12),
            (dict(reasoning_tokens=12), 12),
            (dict(cached_input_tokens=4, output_tokens=6, reasoning_tokens=5, reasoning_included=None), 10),
            (dict(input_tokens=5, cached_input_tokens=4, output_tokens=3,
                  reasoning_tokens=8, reasoning_included=None), 13),
            (dict(output_tokens=6, reasoning_tokens=5, reasoning_included=False), 11),
        )):
            with self.subTest(counters=counters):
                self.root = directory / str(index) / "laneorchestrator"
                self.root.parent.mkdir(mode=0o700)
                self.reserve("one", limits=dict(max_tokens=10), estimate=dict(tokens=5))
                self.op("settle", launch_id="one", status="completed", usage=counters)
                summary = self.summary()
                self.assertEqual(self.op("status")["observed"]["tokens"], minimum)
                self.assertEqual("tokens_over_budget" in summary["issues"], minimum > 10)
                self.assertIn("tokens_usage_unknown", summary["issues"])
                self.assertIsNone(summary["final"]["tokens"])
                self.assertIsNone(summary["available"]["tokens"])

    def test_failed_held_verification_is_superseded_by_a_renamed_retry_only(self):
        session = dict(SESSION, task="task")
        card = plan(FACTS, session, MODELS, [], CFG)
        for held in (False, True):
            with self.subTest(held=held):
                self.root = self.root.with_name("held" if held else "separate")
                request = {"holds": {"verification": {"calls": 1}}} if held else {}
                self.assertTrue(admit(self.root, "task", card, "owner", request, session, MODELS, CFG)["allowed"])
                for name, status in (("verify-0", "failed"), ("verify-1", "completed")):
                    self.assertTrue(self.reserve(name, stage="verification")["allowed"])
                    self.op("settle", launch_id=name, status=status, usage=COUNTS)
                report = self.op("status")
                self.assertEqual(report["remaining_holds"], {})
                self.assertEqual(report["accounting"]["task"]["retries"], int(held))
                result = outcome(self.root, "task", card, PROOF)
                self.assertEqual(result["observed"], dict(tokens=28, microcredits=18))
                self.assertEqual(result["outcome"], "accepted" if held else "failed")

    def test_refused_owner_recheck_revokes_permission_and_keeps_spend(self):
        session = dict(SESSION, task="task")
        withdrawn = dict(session, writable=False)
        card = plan(FACTS, session, MODELS, [], CFG)
        blocked = plan(FACTS, withdrawn, MODELS, [], CFG)
        self.assertEqual(blocked["execution"]["path"], "blocked")
        self.reserve("old")
        self.op("settle", launch_id="old", status="completed", usage=COUNTS)
        for denied in (card, blocked):
            with self.subTest(path=denied["execution"]["path"]):
                self.assertTrue(admit(self.root, "task", card, "owner", {}, session, MODELS, CFG)["allowed"])
                self.assertEqual(outcome(self.root, "task", card, PROOF)["outcome"], "accepted")
                with self.assertRaises(ValueError):
                    admit(self.root, "task", denied, "owner", {}, withdrawn, MODELS, CFG)
                result = outcome(self.root, "task", card, PROOF)
                self.assertEqual(result["outcome"], "blocked")
                self.assertTrue(result["owner_preflight_missing"])
                self.assertEqual(result["calls"], 1)
                self.assertEqual(result["observed"], dict(tokens=14, microcredits=9))
        self.assertTrue(admit(self.root, "task", card, "owner", {}, session, MODELS, CFG)["allowed"])
        self.assertEqual(outcome(self.root, "task", card, PROOF)["outcome"], "accepted")

    def test_owner_rejection_is_scoped_to_a_valid_card_and_existing_task(self):
        session = dict(SESSION, task="task")
        card = plan(FACTS, session, MODELS, [], CFG)
        with self.assertRaises(ValueError):
            admit(self.root, "task", card, "owner", {}, dict(session, writable=False), MODELS, CFG)
        self.assertFalse(self.root.exists())
        admit(self.root, "task", card, "owner", {}, session, MODELS, CFG)
        other = plan(FACTS, dict(session, task="another"), MODELS, [], CFG)
        with self.assertRaises(ValueError):
            admit(self.root, "task", other, "owner", {}, session, MODELS, CFG)
        self.assertEqual(outcome(self.root, "task", card, PROOF)["outcome"], "accepted")
        with self.assertRaisesRegex(ValueError, "expired"):
            admit(self.root, "task", plan(FACTS, session, MODELS, [], CFG, now=1), "owner", {},
                  session, MODELS, CFG)
        self.assertEqual(outcome(self.root, "task", card, PROOF)["outcome"], "blocked")

    def test_first_creation_interruption_never_publishes_an_empty_task_database(self):
        script = textwrap.dedent("""
            import os, sys
            from pathlib import Path
            from laneorchestrator import ledger
            point = sys.argv[2]
            create = ledger.create_private_file_at_locked
            replace = os.replace
            def crash(*args, **kwargs):
                if point == "created":
                    create(*args, **kwargs)
                elif point == "published":
                    replace(*args, **kwargs)
                os._exit(73)
            if point == "created":
                ledger.create_private_file_at_locked = crash
            else:
                ledger.os.replace = crash
            ledger.operate(Path(sys.argv[1]), "task", "init", {})
        """)
        for point in ("created", "before_publish", "published"):
            with self.subTest(point=point):
                self.root = self.root.with_name(point)
                crash = subprocess.run([sys.executable, "-B", "-c", script, str(self.root), point],
                                       cwd=Path(__file__).resolve().parents[1], timeout=15, capture_output=True)
                self.assertEqual(crash.returncode, 73, crash.stderr)
                if point == "published":
                    self.assertFalse(self.op("status")["policy_admitted"])
                else:
                    self.assertFalse(list((self.root / "ledgers").glob("*.sqlite3")))
                    with self.assertRaisesRegex(ValueError, "unknown task ledger"):
                        self.op("status")
                self.assertTrue(self.op("init", limits={"max_calls": 1})["allowed"])
                self.assertTrue(self.reserve("one")["allowed"])
                self.assertIn("call_limit", self.reserve("two")["stop_reasons"])
                self.assertEqual(self.op("status")["calls"], 1)

    def test_publication_failure_cleans_only_the_staged_schema(self):
        with patch("laneorchestrator.ledger.os.replace", side_effect=OSError("interrupted")):
            with self.assertRaises(ValueError):
                self.reserve("one")
        directory = self.root / "ledgers"
        self.assertFalse(list(directory.glob("*.tmp")))
        self.assertFalse(list(directory.glob("*.sqlite3")))
        journal = directory / (hashlib.sha256(b"task").hexdigest() + ".sqlite3-journal")
        journal.write_bytes(b"unrecovered evidence")
        journal.chmod(0o600)
        with self.assertRaises(ValueError):
            self.op("init")
        self.assertFalse(list(directory.glob("*.sqlite3")))
        self.assertEqual(journal.read_bytes(), b"unrecovered evidence")

    def test_existing_corrupt_task_database_is_never_reset(self):
        self.root.mkdir(mode=0o700)
        directory = self.root / "ledgers"
        directory.mkdir(mode=0o700)
        path = directory / (hashlib.sha256(b"task").hexdigest() + ".sqlite3")
        for content in (b"", b"unreadable ledger"):
            with self.subTest(length=len(content)):
                path.write_bytes(content)
                path.chmod(0o600)
                identity = path.stat()
                for operation in ("status", "init"):
                    with self.assertRaises(ValueError):
                        self.op(operation)
                with self.assertRaises(ValueError):
                    self.reserve("replacement")
                self.assertEqual(path.read_bytes(), content)
                self.assertTrue(os.path.samestat(identity, path.stat()))

    def test_unknown_task_status_does_not_create_directories_or_a_lock(self):
        with self.assertRaisesRegex(ValueError, "unknown task ledger"):
            self.op("status")
        self.assertFalse(self.root.exists())
        self.root.mkdir(mode=0o700)
        folder = self.root / "ledgers"
        folder.mkdir(mode=0o700)
        with self.assertRaisesRegex(ValueError, "unknown task ledger"):
            self.op("status")
        self.assertEqual(list(folder.iterdir()), [])

    def test_cli_reports_only_controlled_launches_and_does_not_create_forecast_state(self):
        home = self.root.parent
        self.root = home / "laneorchestrator"
        request = home / "observations.json"
        request.write_text(json.dumps({"group": GROUP, "observations": [], "max_age_ms": 1000}))
        with patch.dict(os.environ, {"CODEX_HOME": str(home)}):
            stream = io.StringIO()
            with redirect_stdout(stream):
                self.assertEqual(main(["usage", "forecast", "--request", str(request), "--json"]), 0)
            self.assertEqual(json.loads(stream.getvalue())["data"]["max_age_ms"], 1000)
            self.assertFalse(self.root.exists())
            self.op("init")
            stream = io.StringIO()
            with redirect_stdout(stream):
                self.assertEqual(main(["usage", "status", "--task", "task", "--json"]), 0)
            report = json.loads(stream.getvalue())["data"]["accounting"]
            self.assertEqual(report["task"]["calls"], 0)
            self.assertEqual(report["task"]["final"], dict(tokens=None, microcredits=None))
            self.assertEqual(report["by_agent"], [])

    def test_deadline_is_rechecked_without_expiring_an_inflight_reservation(self):
        self.reserve("a", limits={"deadline_ms": 1200}, critical_path_ms=200)
        self.assertEqual(self.op("status")["accounting"]["deadline_remaining_ms"], 200)
        self.now.return_value = 1201
        self.assertIn("deadline", self.reserve("b", critical_path_ms=1)["stop_reasons"])
        status = self.op("status")
        self.assertEqual(status["accounting"]["deadline_remaining_ms"], -1)
        self.assertEqual(status["active"], 1)
        self.assertFalse(self.op("finish", complete=True)["allowed"])

    def test_parallel_time_retries_and_replay_are_attributed_once(self):
        estimate = dict(tokens=15, microcredits=10)
        self.reserve("a", agent="one", estimate=estimate)
        self.now.return_value = 1005
        self.reserve("b", agent="two", estimate=estimate)
        self.now.return_value = 1020
        self.op("settle", launch_id="a", status="failed", usage=COUNTS)
        self.now.return_value = 1030
        self.reserve("c", agent="two", assignment="a", estimate=estimate)
        event = dict(launch_id="b", status="cancelled", usage=dict(COUNTS, reasoning_included=False))
        self.op("settle", **event)
        self.now.return_value = 1040
        self.op("settle", **event)
        self.op("settle", launch_id="c", status="completed", observed=SETTINGS, usage=COUNTS)
        self.now.return_value = 1999
        self.reserve("v", stage="verification")
        self.op("settle", launch_id="v", status="completed", usage=dict(input_tokens=0, output_tokens=0))
        status = self.op("status")
        report = status["accounting"]
        task = report["task"]
        self.assertEqual(task["elapsed_ms"], status["elapsed_ms"])
        self.assertEqual(task["final"], dict(tokens=45, microcredits=None))
        self.assertEqual(task["known_subtotal"], dict(tokens=45, microcredits=27))
        self.assertEqual(task["estimated"], dict(tokens=None, microcredits=None))
        self.assertEqual(task["estimate_coverage"], dict(tokens=3, microcredits=3))
        self.assertEqual(task["runtime_unconfirmed"], 3)
        self.assertEqual(task["retries"], 1)
        self.assertEqual(report["retry_usage"]["final"], dict(tokens=14, microcredits=9))
        self.assertEqual(report["attempts"]["c"]["attempt"], 2)
        self.assertEqual(report["attempts"]["b"]["elapsed_ms"], 25)
        workers = report["by_stage"]["worker"]
        self.assertEqual(workers["elapsed_ms"], 40)
        self.assertEqual(workers["estimated"], dict(tokens=45, microcredits=30))
        self.assertEqual(workers["final"], dict(tokens=45, microcredits=27))
        self.assertEqual(workers["statuses"], dict(completed=1, cancelled=1, failed=1))
        agents = {r["agent"]: r for r in report["by_agent"]}
        self.assertEqual(agents["two"]["retries"], 1)
        self.assertEqual(agents["two"]["final"]["tokens"], 31)
        self.assertEqual(agents["two"]["counters"]["cached_input_tokens"], 12)
        self.assertEqual(agents[None]["final"], dict(tokens=0, microcredits=None))
        self.assertEqual(sum(r["calls"] for r in agents.values()), task["calls"])
        self.assertEqual(self.op("finish", complete=True)["accounting"], report)

    def test_recovery_distinguishes_missing_partial_and_zero(self):
        self.reserve("a", limits={"max_tokens": 100}, estimate={"tokens": 90})
        self.now.return_value = 1050
        report = self.op("status")["accounting"]
        self.assertEqual(report["attempts"]["a"]["last_update_age_ms"], 50)
        self.assertIn("confirm_dispatch", report["attempts"]["a"]["issues"])
        self.assertIsNone(report["task"]["known_subtotal"]["tokens"])
        self.assertIsNone(report["task"]["final"]["microcredits"])
        self.op("reconcile", launch_id="a", status="unresolved")
        self.now.return_value = 5000
        self.assertIn("unresolved_launch", self.op("status")["accounting"]["attempts"]["a"]["issues"])
        self.assertIn("unresolved_launch", self.reserve("b", estimate={"tokens": 1})["stop_reasons"])
        self.op("settle", launch_id="a", status="failed", usage={"cached_input_tokens": 2, "microcredits": 0})
        status = self.op("status")
        self.assertIsNone(status["available"]["tokens"])
        self.assertEqual(status["accounting"]["task"]["final"], dict(tokens=None, microcredits=0))
        self.assertIn("tokens_usage_unknown", status["accounting"]["attempts"]["a"]["issues"])
        self.op("reconcile", launch_id="a", status="failed", usage=dict(COUNTS, microcredits=0))
        self.assertEqual(self.op("status")["accounting"]["task"]["final"], dict(tokens=14, microcredits=0))

    def test_aggregate_marker_cannot_erase_exclusive_charges(self):
        self.reserve("p", stage="coordinator")
        self.op("reconcile", launch_id="p", status="running", usage=COUNTS)
        with self.assertRaises(ValueError):
            self.op("reconcile", launch_id="p", status="running", aggregate=True, usage=None)
        with self.assertRaises(ValueError):
            self.op("settle", launch_id="p", status="completed", usage=dict(COUNTS, microcredits=1))
        self.assertEqual(self.op("status")["observed"]["microcredits"], 9)

    def test_inclusive_usage_is_excluded_until_an_exclusive_replacement(self):
        self.reserve("p", stage="coordinator", agent="team")
        self.reserve("child", parent="p", agent="team")
        self.op("settle", launch_id="child", status="completed", usage=COUNTS)
        self.op("settle", launch_id="p", status="completed", usage=COUNTS, aggregate=True)
        report = self.op("status")["accounting"]
        self.assertEqual(report["task"]["known_subtotal"], dict(tokens=14, microcredits=9))
        self.assertIsNone(report["by_agent"][0]["final"]["tokens"])
        self.assertIn("exclusive_usage_required", report["attempts"]["p"]["issues"])
        self.op("reconcile", launch_id="p", status="completed",
                usage=dict(input_tokens=2, output_tokens=0, microcredits=0))
        self.assertEqual(self.op("status")["accounting"]["task"]["final"], dict(tokens=16, microcredits=9))

    def test_a_telemetry_gap_cannot_reuse_a_stale_running_snapshot(self):
        self.reserve("a", limits=dict(max_tokens=100), estimate={"tokens": 20})
        self.op("reconcile", launch_id="a", status="running", usage=COUNTS)
        self.op("reconcile", launch_id="a", status="running", usage=None)
        self.assertIn("tokens_usage_unknown", self.reserve("b", estimate={"tokens": 1})["stop_reasons"])
        progress = self.op("status")
        self.assertEqual(progress["observed"]["tokens"], 14)
        self.assertIn("usage_gap", progress["accounting"]["attempts"]["a"]["issues"])
        self.op("reconcile", launch_id="a", status="running", usage=COUNTS)
        self.assertTrue(self.reserve("b", estimate={"tokens": 1})["allowed"])

    def test_partial_running_counters_cannot_silently_consume_a_cap(self):
        self.reserve("a", limits=dict(max_tokens=100), estimate={"tokens": 20})
        self.op("reconcile", launch_id="a", status="running", usage={"cached_input_tokens": 110})
        self.assertIn("tokens_usage_unknown", self.reserve("b", estimate={"tokens": 1})["stop_reasons"])
        self.op("reconcile", launch_id="a", status="running",
                usage={"input_tokens": 115, "cached_input_tokens": 110, "output_tokens": 1})
        self.assertIn("tokens_limit", self.reserve("b", estimate={"tokens": 1})["stop_reasons"])

    def test_settings_mismatch_survives_a_later_match_and_reports_the_source(self):
        self.reserve("a", limits={"max_tokens": 10}, estimate={"tokens": 10})
        self.op("reconcile", launch_id="a", status="running", accepted=dict(SETTINGS, effort="low"),
                observed={"model": "other"})
        self.op("settle", launch_id="a", status="completed", observed=SETTINGS, accepted=SETTINGS,
                mismatch=True, usage=COUNTS)
        report = self.op("status")["accounting"]
        self.assertEqual(report["task"]["mismatches"], 1)
        self.assertEqual(report["over_budget"], ["tokens"])
        self.assertEqual(report["attempts"]["a"]["mismatch_sources"],
                         ["accepted.effort", "host", "observed.model"])
        self.assertNotIn(str(self.root), json.dumps(report))
        self.assertNotIn("model-a", json.dumps(report))
        self.assertIn("settings_mismatch", self.reserve("b")["stop_reasons"])

    def test_no_new_assignment_can_refill_a_held_check(self):
        for stage in ("verification", "review"):
            with self.subTest(stage=stage):
                self.root = self.root.with_name(stage)
                self.op("init", limits={"max_retries": 0}, holds={stage: {"calls": 1}})
                self.assertTrue(self.reserve("first", stage=stage)["allowed"])
                self.op("settle", launch_id="first", status="failed")
                self.assertIn("retry_limit", self.reserve("renamed", stage=stage)["stop_reasons"])
                self.assertIn(stage + "_retry_limit", self.op("init", reopen_checks=True)["stop_reasons"])
                report = self.op("status")
                self.assertEqual(report["calls"], 1)
                self.assertEqual(report["accounting"]["hold_blockers"], [stage + "_retry_limit"])

    def test_unfunded_check_is_distinct_from_observed_overspend(self):
        self.op("init", limits=dict(max_tokens=20, max_calls=1),
                holds={"review": dict(calls=1, tokens=10)})
        self.reserve("review", stage="review", estimate={"tokens": 10})
        self.op("settle", launch_id="review", status="failed", usage=COUNTS)
        report = self.op("status")["accounting"]
        self.assertEqual(report["shortfall"], dict(calls=1, tokens=4))
        self.assertEqual(report["over_budget"], [])
        self.assertIsNone(report["retry_usage"])

    def test_zero_concurrency_cannot_fund_a_delegated_check(self):
        result = self.op("init", limits={"max_concurrent": 0}, holds={"verification": {"calls": 1}})
        self.assertIn("verification_capacity_required", result["stop_reasons"])
        self.assertFalse(result["policy_admitted"])
        self.assertEqual(result["remaining_holds"], {})
        self.assertTrue(self.op("init", limits={"max_concurrent": 0},
                                holds={"verification": {"calls": 0}})["allowed"])


class EstimateEvidenceTests(unittest.TestCase):
    def test_cli_reports_cache_sensitivity_without_accessing_task_state(self):
        rates = dict(fresh=200, cached=10, output=1000)
        with tempfile.TemporaryDirectory() as td, patch.dict(os.environ, {"CODEX_HOME": td}):
            path = Path(td) / "request.json"
            def estimate(usage):
                path.write_text(json.dumps(dict(usage=usage, rates=rates)))
                stream = io.StringIO()
                with redirect_stdout(stream):
                    self.assertEqual(main(["usage", "estimate", "--request", str(path), "--json"]), 0)
                return json.loads(stream.getvalue())["data"]

            before = estimate(dict(input_tokens=1000, cached_input_tokens=950, output_tokens=10))
            after = estimate(dict(input_tokens=500, cached_input_tokens=0, output_tokens=10))
            self.assertEqual(before, dict(estimated_microcredits=29500, no_cache_microcredits=210000,
                                          uncached_input_tokens=50, counted_output_tokens=10,
                                          total_tokens=1010))
            self.assertLess(after["total_tokens"], before["total_tokens"])
            self.assertGreater(after["estimated_microcredits"], before["estimated_microcredits"])
            self.assertEqual(after["estimated_microcredits"], after["no_cache_microcredits"])
            self.assertEqual(list(Path(td).iterdir()), [path])

    def test_unknowns_and_separate_reasoning_in_cache_scenarios(self):
        from laneorchestrator.usage import estimate_usage
        prices = dict(fresh="2.5", cached="0.25", output="8.2")
        missing = estimate_usage(dict(input_tokens=3, output_tokens=2), prices)
        self.assertIsNone(missing["uncached_input_tokens"])
        self.assertIsNone(missing["estimated_microcredits"])
        self.assertEqual(missing["total_tokens"], 5)
        self.assertEqual(missing["no_cache_microcredits"], 24)
        separate = dict(input_tokens=3, cached_input_tokens=2, output_tokens=2,
                        reasoning_tokens=1, reasoning_included=False)
        result = estimate_usage(separate, prices)
        self.assertEqual(result["total_tokens"], 6)
        self.assertEqual(result["counted_output_tokens"], 3)
        self.assertEqual(result["estimated_microcredits"], 28)
        self.assertEqual(result["no_cache_microcredits"], 33)
        for override in ({"input_tokens": None}, {"output_tokens": None},
                         {"reasoning_included": None}, {"reasoning_tokens": None}):
            unknown = estimate_usage(dict(separate, **override), prices)
            for key in ("total_tokens", "estimated_microcredits", "no_cache_microcredits"):
                self.assertIsNone(unknown[key])
        with self.assertRaises(ValueError):
            estimate_usage(dict(separate, cached_input_tokens=4), prices)

    def test_age_filter_preserves_the_p90_boundary_and_exposes_exclusions(self):
        group = GROUP
        rows = [dict(id=str(i), group=group, status="completed", tokens=i, microcredits=i * 2,
                     observed_ms=900) for i in range(1, 21)]
        excluded = [dict(rows[0], id="stale", observed_ms=899), dict(rows[0], id="future", observed_ms=1001),
                    dict(rows[0], id="undated", observed_ms=None), dict(rows[0], id="other", group=dict(group, model="n"))]
        with patch("laneorchestrator.usage.time.time_ns", return_value=1_000_000_000):
            result = forecast(group, rows + excluded, max_age_ms=100)
            self.assertEqual(result["excluded"], dict(stale=1, future=1, undated=1, other_group=1))
            self.assertEqual(result["estimate"], dict(tokens=18, microcredits=36))
            self.assertEqual(result["observations"], 20)
            self.assertIsNone(forecast(group, rows[:-1] + excluded, max_age_ms=100)["estimate"]["tokens"])
            for bad in (False, -1, "100"):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    forecast(group, rows, max_age_ms=bad)

    def test_ambiguous_or_partial_counters_cannot_be_priced(self):
        rates = dict(fresh=1, cached=1, output=1)
        self.assertIsNone(estimate_microcredits(dict(cached_input_tokens=2, reasoning_tokens=1), rates))
        self.assertIsNone(estimate_microcredits(dict(COUNTS, reasoning_included=None), rates))

    def test_duplicate_or_malformed_forecast_history_cannot_hide_behind_another_group(self):
        group = GROUP
        observation = dict(id="a", group=group, status="completed", tokens=1, microcredits=2)
        for other in (dict(observation, group=dict(group, effort="low")),
                      dict(observation, id="b", group=None),
                      dict(observation, id="c", group=dict(group, model="other"), tokens=-1)):
            with self.subTest(other=other), self.assertRaises(ValueError):
                forecast(group, [observation, other])
