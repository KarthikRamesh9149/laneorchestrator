"""Local accounting only. No provider requests."""
import concurrent.futures
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest

from laneorchestrator.host import HostSession
from laneorchestrator.ledger import operate, status_summary
from laneorchestrator.usage import estimate_microcredits, forecast

SETTINGS = {"model": "gpt-6.3-astra", "effort": "high"}
USAGE = dict(input_tokens=50, cached_input_tokens=40, output_tokens=10, microcredits=8)
LIMITS = dict(max_tokens=100, max_microcredits=20)


def reserve(name="job", **options):
    return dict(dict(launch_id=name, assignment=name, stage="worker", requested=SETTINGS,
                     estimate=dict(tokens=70, microcredits=10)), **options)


def receipt(launch, thread, *, task="task", fresh=True):
    """A new connection for each receipt, with synthetic host evidence."""
    host = HostSession("connection-" + launch, task=task)
    host.bind(launch, thread, "turn-" + launch, SETTINGS, accepted=SETTINGS, fresh=fresh)
    return host.settlement(launch)["host_thread"]


@unittest.skipUnless(os.name == "posix", "POSIX private state")
class LedgerTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve() / "state"

    def run_op(self, op, **data):
        return operate(self.root, "task", op, data)

    def launch(self, name="job", **options):
        return self.run_op("reserve", **reserve(name, **options))

    def test_one_atomic_winner_for_last_slot_even_on_first_use(self):
        barrier = threading.Barrier(2)

        def launch(name):
            barrier.wait(timeout=10)
            return self.launch(name, limits={"max_calls": 1})

        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(launch, ("api", "ui")))
        self.assertEqual(sorted(r["allowed"] for r in results), [False, True])
        self.assertEqual(self.run_op("status")["calls"], 1)
        self.assertTrue(operate(self.root, "task2", "reserve", reserve())["allowed"])

    def test_initialise_review_without_a_worker(self):
        policy = dict(holds={"review": dict(calls=1, tokens=20, microcredits=10)},
                      limits=dict(LIMITS, max_calls=1), review_required=True)
        self.assertFalse(self.run_op("init", review_required=True)["allowed"])
        self.assertFalse(self.run_op("init", **dict(policy, limits={"max_calls": 0}))["allowed"])
        initial = self.run_op("init", **policy)
        self.assertEqual(initial["remaining_holds"], policy["holds"])
        self.assertEqual(initial["calls"], 0)
        self.assertTrue(self.run_op("init", **policy)["allowed"])
        self.assertFalse(self.launch(review_required=True)["allowed"])
        self.assertTrue(self.launch("review", stage="review")["allowed"])
        self.assertFalse(self.run_op("init", **policy)["allowed"])

    def test_receipt_is_validated_once_and_never_replaced_or_erased(self):
        self.launch()
        thread = receipt("job", "private-thread")
        running = dict(launch_id="job", status="running", usage=USAGE)
        for invalid in (None, {}, dict(thread, fresh=1), dict(thread, digest="id"), dict(thread, turn_digest="turn"),
                        dict(thread, scope="unknown"), dict(thread, namespace="a" * 64),
                        dict(thread, thread_id="private"), receipt("job", "private-thread", task="other")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.run_op("reconcile", **running, host_thread=invalid)
        self.assertEqual(self.run_op("status")["observed"]["tokens"], 0)
        self.run_op("reconcile", **running, host_thread=thread)
        self.run_op("settle", **dict(running, status="completed"))
        for changed in (dict(thread, fresh=False), receipt("job", "another"), receipt("job", "x", task=None)):
            with self.subTest(changed=changed), self.assertRaisesRegex(ValueError, "cannot change host thread"):
                self.run_op("reconcile", launch_id="job", status="completed", host_thread=changed,
                            usage=dict(USAGE, output_tokens=15))
        status = self.run_op("status")
        self.assertEqual(status["observed"]["tokens"], 60)
        self.assertEqual(status["launches"][0]["host_thread"], thread)
        self.assertNotIn("private-thread", repr(status))
        self.assertNotIn(b"private-thread", next((self.root / "ledgers").glob("*.sqlite3")).read_bytes())

    def test_manual_history_can_gain_missing_receipts_without_changing_spend(self):
        holds = {"review": {"calls": 1}}
        self.launch(holds=holds)
        self.run_op("settle", launch_id="job", status="completed", usage=USAGE)
        self.launch("check", stage="review")
        manual = self.run_op("settle", launch_id="check", status="completed", usage=USAGE)
        self.assertEqual(manual["remaining_holds"], {})
        mixed = self.run_op("reconcile", launch_id="job", status="completed", host_thread=receipt("job", "one"))
        self.assertEqual(mixed["remaining_holds"], holds)
        self.assertEqual(mixed["launches"][-1]["review_identity_issue"], "review_thread_missing")
        complete = self.run_op("reconcile", launch_id="check", status="completed",
                               host_thread=receipt("check", "two"))
        self.assertEqual(complete["remaining_holds"], {})
        self.assertEqual(complete["observed"], manual["observed"])
        self.assertEqual(complete["calls"], manual["calls"])

    def test_ineligible_review_preserves_charges_and_cannot_fund_an_oversized_retry(self):
        self.launch(holds={"review": {"calls": 1, "tokens": 30}}, limits={"max_tokens": 100})
        self.run_op("settle", launch_id="job", status="completed", usage=USAGE,
                    host_thread=receipt("job", "shared"))
        options = dict(stage="review", assignment="review", review_required=True, estimate={"tokens": 30})
        self.assertTrue(self.launch("check", **options)["allowed"])
        self.run_op("reconcile", launch_id="check", status="running", usage=dict(input_tokens=8, output_tokens=2),
                    host_thread=receipt("check", "shared", fresh=False))
        terminal = dict(launch_id="check", status="completed", usage=dict(input_tokens=15, output_tokens=5))
        self.run_op("settle", **terminal)
        with self.assertRaisesRegex(ValueError, "cannot change host thread"):
            self.run_op("reconcile", **terminal, host_thread=receipt("check", "new"))
        self.run_op("reconcile", **terminal)
        self.assertIn("tokens_limit", self.launch("retry", **options)["stop_reasons"])
        status = self.run_op("status")
        self.assertEqual(status["accounting"]["task"]["final"]["tokens"], 80)
        self.assertEqual(status["accounting"]["shortfall"], {"tokens": 10})
        self.assertEqual(status["calls"], 2)
        self.assertEqual(status["launches"][-1]["review_identity_issue"], "review_thread_reused")

    def test_distinctness_includes_coordinator_and_failed_worker_before_successful_retry(self):
        self.launch("owner", stage="coordinator", holds={"review": {"calls": 1}})
        self.run_op("settle", launch_id="owner", status="completed", host_thread=receipt("owner", "owner"))
        for launch, status in (("initial", "failed"), ("retry", "completed")):
            self.assertTrue(self.launch(launch, assignment="worker")["allowed"])
            self.run_op("settle", launch_id=launch, status=status, host_thread=receipt(launch, launch))
        for name, thread in (("review", "initial"), ("second", "owner")):
            review = self.launch(name, stage="review", assignment="review", review_required=True)
            self.assertTrue(review["allowed"])
            self.run_op("settle", launch_id=name, status="completed", usage=USAGE,
                        host_thread=receipt(name, thread))
            report = self.run_op("status")
            self.assertIn("review", report["remaining_holds"])
            self.assertIn("review_thread_reused", report["accounting"]["attempts"][name]["issues"])
        self.assertEqual(report["observed"]["tokens"], 120)
        self.assertEqual(status_summary(report)["issues"]["review_thread_reused"], 2)
        self.assertIn("review_retry_limit", report["accounting"]["hold_blockers"])

    def test_unknown_or_incomparable_history_and_resumed_reviews_keep_the_hold(self):
        for worker, review, reason in (
            ({}, receipt("check", "two"), "review_thread_history_incomplete"),
            ({"host_thread": receipt("job", "one", task=None)}, receipt("check", "two", task=None),
             "review_thread_scope_mismatch"),
            ({"host_thread": receipt("job", "one")}, receipt("check", "two", fresh=False),
             "review_thread_not_fresh"),
        ):
            with self.subTest(reason=reason):
                self.root = self.root.with_name(reason)
                self.launch(holds={"review": {"calls": 1}})
                self.run_op("settle", launch_id="job", status="completed", **worker)
                self.launch("check", stage="review")
                result = self.run_op("settle", launch_id="check", status="completed", usage=USAGE,
                                     host_thread=review)
                self.assertIn("review", result["remaining_holds"])
                self.assertEqual(result["launches"][-1]["review_identity_issue"], reason)
                self.assertEqual(result["observed"]["tokens"], 60)

    def test_review_gate_fails_closed_and_reopens_after_failed_check(self):
        self.assertFalse(self.launch(review_required=True)["allowed"])
        self.assertFalse(self.launch(review_required=True, holds={"review": {"calls": 0}})["allowed"])
        self.assertTrue(self.launch(review_required=True, holds={"review": {"calls": 1}},
                                    limits={"max_retries": 2})["allowed"])
        self.assertFalse(self.launch("review", stage="review")["allowed"])
        self.run_op("settle", launch_id="job", status="completed")
        self.launch("review", stage="review")
        status = self.run_op("settle", launch_id="review", status="failed")
        self.assertEqual(status["remaining_holds"], {"review": {"calls": 1}})
        self.launch("again", stage="review", assignment="review")
        self.run_op("settle", launch_id="again", status="completed")
        self.assertEqual(self.run_op("status")["remaining_holds"], {})
        self.assertEqual(self.launch("changed", review_required=True)["remaining_holds"],
                         {"review": {"calls": 1}})
        self.run_op("settle", launch_id="changed", status="completed")
        self.assertTrue(self.launch("final", stage="review", assignment="review",
                                    retry_reason="changed_diff", review_required=True)["allowed"])

    def test_reopening_needs_a_remaining_attempt_for_review(self):
        self.run_op("init", holds={"review": {"calls": 1}}, limits={"max_retries": 0}, review_required=True)
        self.assertTrue(self.launch("review", stage="review", review_required=True)["allowed"])
        self.run_op("settle", launch_id="review", status="completed")
        result = self.run_op("init", reopen_checks=True, review_required=True)
        self.assertIn("review_retry_limit", result["stop_reasons"])
        self.assertFalse(result["launches"][0].get("invalidated"))
        self.assertIn("review_retry_limit", self.launch("rework", review_required=True)["stop_reasons"])

    def test_refresh_cannot_raise_the_recorded_host_launch_ceiling(self):
        self.assertTrue(self.launch("first", launch_limit=1)["allowed"])
        self.run_op("settle", launch_id="first", status="completed")
        for options in ({"launch_limit": 2}, {}):
            self.assertIn("call_limit", self.launch("second", **options)["stop_reasons"])

    def test_partial_snapshots_do_not_imply_final_usage(self):
        self.launch(limits=LIMITS)
        self.run_op("reconcile", launch_id="job", status="running", usage=USAGE)
        self.run_op("settle", launch_id="job", status="failed", usage=None)
        self.assertIn("tokens_usage_unknown", self.launch("more")["stop_reasons"])
        status = self.run_op("reconcile", launch_id="job", status="failed", usage=USAGE, mismatch=True)
        self.assertEqual(status["observed"]["tokens"], 60)
        self.assertTrue(status["launches"][0]["mismatch"])

    def test_review_and_worker_cannot_both_win(self):
        self.run_op("init", holds={"review": {"calls": 1}})
        barrier = threading.Barrier(2)

        def launch(stage):
            barrier.wait(timeout=10)
            return self.launch(stage, stage=stage, **({"diff_id": "f"*64} if stage == "review" else {}))

        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(launch, ("review", "worker")))
        self.assertEqual(sum(r["allowed"] for r in results), 1)
        self.assertEqual(self.run_op("status")["active"], 1)
        if results[0]["allowed"]:
            self.assertEqual(results[0]["launches"][0]["diff_id"], "f"*64)

    def test_hard_limit_needs_host_evidence_on_every_attempt(self):
        self.assertFalse(self.launch(limits=dict(hard_cap_required=True))["allowed"])
        self.assertTrue(self.launch(limits=dict(hard_cap_required=True), hard_cap_confirmed=True)["allowed"])
        self.assertFalse(self.launch("other")["allowed"])

    def test_coordinator_and_two_children_share_one_spend_limit(self):
        self.launch("parent", stage="coordinator", limits={"max_tokens": 210})
        self.assertTrue(self.launch(parent="parent")["allowed"])
        self.assertTrue(self.launch("two", parent="parent")["allowed"])
        self.assertFalse(self.launch("three", parent="parent")["allowed"])
        self.run_op("settle", launch_id="two", status="completed", usage=USAGE)
        self.assertIn("tokens_limit", self.launch("three", parent="parent")["stop_reasons"])

    def test_verification_and_review_do_not_overlap(self):
        self.launch("checks", stage="verification")
        self.assertFalse(self.launch("review", stage="review")["allowed"])
        self.run_op("settle", launch_id="checks", status="completed")
        self.assertTrue(self.launch("review", stage="review", diff_id="a"*64)["allowed"])
        self.assertFalse(self.launch("edits")["allowed"])

    def test_finish_requires_explicit_success_and_resolved_accounting(self):
        self.launch(limits=LIMITS)
        for invalid in ({}, {"complete": 1}, {"complete": False}, {"complete": True, "retain": 1}):
            with self.assertRaises(ValueError):
                self.run_op("finish", **invalid)
        self.assertFalse(self.run_op("finish", complete=True)["allowed"])
        self.run_op("settle", launch_id="job", status="completed")
        self.assertFalse(self.run_op("finish", complete=True)["allowed"])
        self.run_op("reconcile", launch_id="job", status="completed", usage=USAGE)
        self.assertTrue(self.run_op("finish", complete=True, retain=True)["retained"])
        self.assertTrue(self.run_op("status")["closed"])
        self.assertFalse(self.launch("other")["allowed"])
        self.assertFalse(self.run_op("finish", complete=True)["retained"])
        with self.assertRaises(ValueError):
            self.run_op("status")
        self.assertFalse(list((self.root / "ledgers").glob("*.sqlite3")))

    def test_finish_never_discards_outstanding_review(self):
        self.run_op("init", holds=dict(review=dict(calls=1), verification=dict(calls=0)))
        self.assertFalse(self.run_op("finish", complete=True, verification_complete=True)["allowed"])
        self.assertFalse(self.launch("review", stage="review")["allowed"])
        self.assertTrue(self.launch("review", stage="review", verification_complete=True)["allowed"])
        self.run_op("settle", launch_id="review", status="completed")
        self.assertTrue(self.run_op("finish", complete=True)["allowed"])

    def test_owner_verification_can_be_attested_at_completion(self):
        self.run_op("init", holds=dict(verification=dict(calls=0)))
        self.assertFalse(self.run_op("finish", complete=True)["allowed"])
        self.assertTrue(self.run_op("finish", complete=True, verification_complete=True)["allowed"])

    def test_review_requires_successful_delegated_verification_when_held(self):
        self.run_op("init", holds=dict(review=dict(calls=1), verification=dict(calls=1)))
        self.assertFalse(self.launch("review", stage="review", verification_complete=True)["allowed"])
        self.launch("checks", stage="verification")
        self.run_op("settle", launch_id="checks", status="failed")
        self.assertFalse(self.launch("review", stage="review")["allowed"])
        self.launch("again", assignment="checks", stage="verification")
        self.run_op("settle", launch_id="again", status="completed")
        self.assertTrue(self.launch("review", stage="review")["allowed"])

    def test_calls_concurrency_and_duplicate_ids(self):
        self.assertTrue(self.launch()["allowed"])
        self.assertIn("duplicate_launch", self.launch()["stop_reasons"])
        self.assertIn("assignment_active", self.launch("duplicate", assignment="job")["stop_reasons"])
        self.assertTrue(self.launch("ui")["allowed"])
        self.assertIn("concurrency_limit", self.launch("blocked")["stop_reasons"])
        for idx in range(6):
            self.run_op("settle", launch_id="job" if not idx else str(idx), status="failed")
            self.assertTrue(self.launch(str(idx + 1))["allowed"])
        self.assertIn("call_limit", self.launch("overflow")["stop_reasons"])

    def test_retry_limits_and_explicit_second_justification(self):
        self.launch()
        self.run_op("settle", launch_id="job", status="failed")
        self.assertTrue(self.launch("retry", assignment="job")["allowed"])
        self.run_op("settle", launch_id="retry", status="failed")
        self.assertIn("retry_limit", self.launch("retry2", assignment="job")["stop_reasons"])
        for retries in (0, 2):
            def call(op, **data):
                return operate(self.root, "t" + str(retries), op, data)
            call("reserve", **reserve(limits=dict(max_retries=retries)))
            call("settle", launch_id="job", status="failed")
            result = call("reserve", **reserve("r1", assignment="job"))
            self.assertEqual(result["allowed"], bool(retries))
            if retries:
                call("settle", launch_id="r1", status="failed")
                self.assertFalse(call("reserve", **reserve("r2", assignment="job"))["allowed"])
                self.assertTrue(call("reserve", **reserve("r2", assignment="job",
                                                          retry_reason="new_hypothesis"))["allowed"])

    def test_preserve_checks_until_they_are_converted(self):
        holds = dict(review=dict(calls=1, tokens=20, microcredits=5),
                     verification=dict(calls=1, tokens=10, microcredits=5))
        self.assertFalse(self.launch(holds=holds, limits=dict(LIMITS, max_calls=2))["allowed"])
        result = self.launch(holds=holds, limits=dict(LIMITS, max_calls=3))
        self.assertEqual(result["available"], dict(calls=0, tokens=0, microcredits=0))
        self.run_op("settle", launch_id="job", status="completed", usage=USAGE)
        self.assertFalse(self.launch("extra", estimate=dict(tokens=1, microcredits=1))["allowed"])
        with self.assertRaises(ValueError):
            self.launch("extra", limits={"max_calls": 8}, holds={})
        check = self.launch("check", stage="verification", estimate=dict(tokens=10, microcredits=5))
        self.assertTrue(check["allowed"])
        self.assertEqual(check["remaining_holds"], {"review": holds["review"]})
        self.run_op("settle", launch_id="check", status="completed",
                    usage=dict(input_tokens=10, output_tokens=0, microcredits=5))
        review = self.launch("review", stage="review", estimate=dict(tokens=25, microcredits=7))
        self.assertTrue(review["allowed"])
        self.assertEqual(review["remaining_holds"], {})
        self.assertEqual(review["available"], dict(calls=0, tokens=5, microcredits=0))

    def test_credit_and_token_limits_require_complete_estimates(self):
        for dimension in ("tokens", "microcredits"):
            for bad in (None, 0, 101):
                estimate = dict(tokens=10, microcredits=5)
                estimate[dimension] = bad
                self.assertFalse(self.launch(limits=LIMITS, estimate=estimate)["allowed"])
        self.assertFalse(self.launch(limits=LIMITS, holds={"review": {"calls": 1}})["allowed"])
        self.assertFalse(self.launch(limits={"max_calls": 0})["allowed"])
        self.assertFalse(self.launch(limits={"max_tokens": 0})["allowed"])
        self.assertFalse(self.launch(limits={"max_concurrent": 0})["allowed"])
        self.assertFalse(self.launch(limits={"deadline_ms": int(time.time()*1000)+1000},
                                     critical_path_ms=5000)["allowed"])

    def test_snapshot_is_monotonic_no_double_counting_cache_or_reasoning(self):
        self.launch(limits=LIMITS)
        snapshot = dict(launch_id="job", status="running",
                        usage=dict(USAGE, reasoning_tokens=5, tool_ms=10))
        first = self.run_op("reconcile", **snapshot)
        self.assertEqual(first["observed"], dict(tokens=60, microcredits=8))
        self.assertEqual(first["reserved"], dict(tokens=10, microcredits=2))
        self.assertEqual(self.run_op("reconcile", **snapshot)["launches"], first["launches"])
        self.assertFalse(self.launch("more", estimate=dict(tokens=31, microcredits=1))["allowed"])
        with self.assertRaises(ValueError):
            self.run_op("reconcile", launch_id="job", status="running", usage=dict(USAGE, input_tokens=49))
        snapshot["usage"]["output_tokens"] = 65
        snapshot["status"] = "completed"
        last = self.run_op("settle", **snapshot)
        self.assertEqual(last["observed"], dict(tokens=115, microcredits=8))
        self.assertEqual(last["totals"]["tool_ms"], 10)
        self.assertEqual(self.run_op("settle", **snapshot)["launches"], last["launches"])
        self.assertFalse(self.launch("more")["allowed"])
        with self.assertRaises(ValueError):
            self.run_op("settle", launch_id="job", status="failed")

    def test_restart_unresolved_ack_and_missing_final_counters(self):
        self.launch(limits=LIMITS)
        self.assertEqual(self.run_op("status")["reserved"]["tokens"], 70)
        self.run_op("reconcile", launch_id="job", status="unresolved")
        self.assertFalse(self.launch("more", estimate=dict(tokens=1, microcredits=1))["allowed"])
        self.run_op("settle", launch_id="job", status="cancelled", usage=None)
        self.assertFalse(self.launch("more", estimate=dict(tokens=1, microcredits=1))["allowed"])
        status = self.run_op("reconcile", launch_id="job", status="cancelled", usage=USAGE)
        self.assertEqual(status["calls"], 1)
        self.assertEqual(status["observed"]["tokens"], 60)
        self.assertTrue(self.launch("more", estimate=dict(tokens=40, microcredits=12))["allowed"])

    def test_aggregate_and_ambiguous_counters_never_fabricate_coverage(self):
        self.launch("parent", stage="coordinator", limits={"max_tokens": 1000})
        self.launch(parent="parent")
        self.run_op("settle", launch_id="job", status="completed",
                    usage=dict(USAGE, reasoning_tokens=5, reasoning_included=None))
        result = self.run_op("settle", launch_id="parent", status="completed",
                             aggregate=True, usage=USAGE)
        self.assertEqual(result["observed"]["tokens"], 60)
        self.assertEqual(result["unknown"]["tokens"], 2)
        self.assertFalse(self.launch("more")["allowed"])

    def test_running_inclusive_counter_halts_capped_dispatch_until_reconciled(self):
        self.launch("parent", stage="coordinator", limits=dict(max_tokens=100, max_microcredits=50),
                    estimate=dict(tokens=10, microcredits=2))
        inclusive = dict(input_tokens=100, output_tokens=20, microcredits=60)
        report = self.run_op("reconcile", launch_id="parent", status="running",
                             aggregate=True, usage=inclusive)
        self.assertEqual(report["unknown"], dict(tokens=1, microcredits=1))
        self.assertEqual(report["launches"][0]["usage"], inclusive)
        refused = self.launch("child", parent="parent")
        self.assertEqual(set(refused["stop_reasons"]), {"tokens_usage_unknown", "microcredits_usage_unknown"})
        self.assertEqual(refused["calls"], 1)
        self.run_op("reconcile", launch_id="parent", status="running", usage={"input_tokens": 8})
        self.assertFalse(self.launch("child", parent="parent")["allowed"])
        self.run_op("reconcile", launch_id="parent", status="running",
                    usage=dict(input_tokens=8, output_tokens=2, microcredits=3))
        self.assertTrue(self.launch("child", parent="parent")["allowed"])

    def test_running_aggregate_with_no_counters_cannot_use_its_original_allowance(self):
        self.launch("parent", stage="coordinator", limits={"max_tokens": 200})
        self.run_op("reconcile", launch_id="parent", status="running", aggregate=True, usage=None)
        self.assertIn("tokens_usage_unknown", self.launch("child", parent="parent")["stop_reasons"])

    def test_new_review_reserve_cannot_weaken_existing_holds_or_raise_limits(self):
        verification = dict(verification=dict(calls=1, tokens=5, microcredits=1))
        self.launch(limits=LIMITS, holds=verification)
        self.run_op("settle", launch_id="job", status="completed", usage=USAGE)
        proposed = dict(verification, review=dict(calls=1, tokens=40, microcredits=5))
        refused = self.run_op("init", review_required=True, holds=proposed)
        self.assertIn("tokens_limit", refused["stop_reasons"])
        self.assertEqual(self.run_op("status")["remaining_holds"], verification)
        proposed["review"]["tokens"] = 35
        with self.assertRaises(ValueError):
            self.run_op("init", review_required=True, holds=proposed, limits=dict(LIMITS, max_tokens=200))
        with self.assertRaises(ValueError):
            self.run_op("init", review_required=True, holds={"review": proposed["review"]})
        self.assertTrue(self.run_op("init", review_required=True, holds=proposed)["allowed"])
        self.assertEqual(self.run_op("status")["remaining_holds"], proposed)
        with self.assertRaises(ValueError):
            self.run_op("init", review_required=True, holds=verification)

    def test_rerouting_keeps_requested_accepted_and_observed_distinct(self):
        self.launch(agent="python-pro", card_id="a"*64, host_fingerprint="b"*64)
        other = dict(model="other", effort=None)
        result = self.run_op("reconcile", launch_id="job", status="running",
                             accepted=SETTINGS, observed=other)
        launch = result["launches"][0]
        self.assertEqual(launch["requested"], SETTINGS)
        self.assertEqual(launch["accepted"], SETTINGS)
        self.assertEqual(launch["observed"], other)
        self.assertTrue(launch["mismatch"])
        self.run_op("settle", launch_id="job", status="completed", observed=SETTINGS)
        self.assertIn("settings_mismatch", self.launch("dependent")["stop_reasons"])

    def test_invalid_fields_and_recursion_fail_closed(self):
        for data in [dict(limits={"max_concurrent": 3}), dict(limits={"max_calls": 9}),
                     dict(limits={"max_retries": 3}), dict(estimate={"tokens": True}),
                     dict(message="sensitive"), dict(assignment="/tmp/foo"), dict(stage="other"),
                     dict(review_required="true"), dict(diff_id="b"*64),
                     dict(card_id="untrusted"), dict(parent="missing")]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                self.launch(**data)
        self.launch()
        with self.assertRaises(ValueError):
            self.launch("child", parent="job")
        for usage in (dict(USAGE, cached_input_tokens=100), dict(USAGE, output_tokens=-1),
                      dict(USAGE, secret="invalid"), dict(USAGE, reasoning_tokens=11)):
            with self.assertRaises(ValueError):
                self.run_op("settle", launch_id="job", status="completed", usage=usage)
        self.assertEqual(self.run_op("status")["active"], 1)

    def test_private_permissions_and_redirects(self):
        with self.assertRaises(ValueError):
            operate(self.root, "../task", "reserve", reserve())
        self.launch()
        directory = self.root / "ledgers"
        path, = directory.glob("*.sqlite3")
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(directory.stat().st_mode & 0o777, 0o700)
        other = self.root / "other"
        other.write_text("untouched")
        path.with_name(path.name + "-journal").symlink_to(other)
        with self.assertRaises(ValueError):
            self.run_op("status")
        path.with_name(path.name + "-journal").unlink()
        path.unlink()
        path.symlink_to(other)
        with self.assertRaises(ValueError):
            self.run_op("status")
        self.assertEqual(other.read_text(), "untouched")


class ForecastTests(unittest.TestCase):
    def test_forecast_requires_comparability_failures_and_coverage(self):
        group = dict(task_type="code", scope="small", role="python", model="m",
                     effort="high", host_version="1", service_tier="standard", context_size="short")
        rows = [dict(id=str(i), group=group, status="failed" if i % 2 else "completed",
                     tokens=i, microcredits=i*10) for i in range(1, 21)]
        other = dict(rows[0], id="other", group=dict(group, effort="low"))
        self.assertIsNone(forecast(group, rows[:-1]+[other])["estimate"]["tokens"])
        self.assertEqual(forecast(group, rows+[other])["estimate"], dict(tokens=18, microcredits=180))
        rows[0]["tokens"] = None
        self.assertIsNone(forecast(group, rows)["estimate"]["tokens"])

    def test_credit_estimate_uses_total_input_and_output_once(self):
        rates = dict(fresh="50", cached="2.5", output="250")
        counts = dict(input_tokens=50000, cached_input_tokens=40000,
                      output_tokens=2000, reasoning_tokens=100)
        self.assertEqual(estimate_microcredits(counts, rates), 1100000)
        self.assertIsNone(estimate_microcredits(dict(counts, reasoning_included=None), rates))
        self.assertEqual(estimate_microcredits(dict(counts, reasoning_included=False), rates), 1125000)
