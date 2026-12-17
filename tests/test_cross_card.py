"""Exercise dispatch boundaries with local cards and synthetic host receipts."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import tempfile
from threading import Barrier
import time
import unittest
from unittest.mock import patch

from laneorchestrator.cli import main
from laneorchestrator.dispatch import admit, outcome
from laneorchestrator.host import thread_digest
from laneorchestrator.ledger import operate
from tests.test_ledger import receipt
from laneorchestrator.workflow import digest, plan
from tests.test_routing_v3 import CFG, FACTS, MODELS, PACKETS, RISK, SESSION


SERIAL = dict(SESSION, independent=False, isolated_writes=False)
PROOF = dict(diff_id="a" * 64, checks_passed=True, scope_ok=True, blockers=False)
REVIEW = dict(launch_id="review", diff_id=PROOF["diff_id"], verification_complete=True)
HOLD = dict(holds={"review": {"calls": 1}})
REVIEWED = dict(PROOF, review=dict(launch_id="review", diff_id=PROOF["diff_id"],
                                 verdict="pass", independent=True))


@unittest.skipUnless(os.name == "posix", "POSIX private state")
class CrossCardTests(unittest.TestCase):
    def setUp(self):
        private = tempfile.TemporaryDirectory()
        self.addCleanup(private.cleanup)
        self.root = Path(private.name).resolve() / "state"

    def select(self, card, assignment, session=SESSION, **request):
        return admit(self.root, "sample", card, assignment, request, session, MODELS, CFG)

    def op(self, operation, **request):
        return operate(self.root, "sample", operation, request)

    def settle(self, launch_id, status="completed"):
        self.op("settle", launch_id=launch_id, status=status, usage={"microcredits": 7})

    def test_direct_owner_and_reviewer_cannot_share_a_thread_across_reconnects(self):
        card = plan(RISK, SESSION, MODELS, [], CFG)
        original = thread_digest("sample", "private-owner-thread")
        init = dict(HOLD, owner_thread_digest=original)
        self.assertTrue(self.select(card, "owner", **init)["allowed"])
        # Another owner takes over after an interruption. Both are disqualified.
        self.assertTrue(self.select(card, "owner", owner_thread_digest=thread_digest("sample", "second"))["allowed"])
        self.assertTrue(self.select(card, "owner")["allowed"])
        self.assertTrue(self.select(card, "review", **REVIEW)["allowed"])
        self.op("settle", launch_id="review", status="completed", usage={"microcredits": 23},
                host_thread=receipt("review", "private-owner-thread", task="sample"))
        report = self.op("status")
        self.assertEqual(report["launches"][0]["review_identity_issue"], "review_thread_reused")
        self.assertEqual(report["remaining_holds"], HOLD["holds"])
        self.assertNotIn("private-owner-thread", repr(report))
        self.assertEqual(outcome(self.root, "sample", card, REVIEWED)["outcome"], "awaiting_review")
        self.assertFalse(self.op("finish", complete=True)["allowed"])
        self.assertTrue(self.select(card, "review", **dict(REVIEW, launch_id="new"))["allowed"])
        self.op("settle", launch_id="new", status="completed", usage={"microcredits": 19},
                host_thread=receipt("new", "separate", task="sample"))
        proof = dict(REVIEWED, review=dict(REVIEWED["review"], launch_id="new"))
        result = outcome(self.root, "sample", card, proof)
        self.assertEqual(result["outcome"], "accepted")
        self.assertEqual(result["observed"]["microcredits"], 42)

    def test_owner_fingerprint_requires_comparable_review_evidence(self):
        card = plan(RISK, SESSION, MODELS, [], CFG)
        for index, event in enumerate(({}, dict(host_thread=receipt("review", "private", task=None)))):
            self.root = self.root.with_name("state-" + str(index))
            self.select(card, "owner", **HOLD, owner_thread_digest=thread_digest("sample", "owner"))
            self.select(card, "review", **REVIEW)
            self.op("settle", launch_id="review", status="completed", **event)
            self.assertEqual(outcome(self.root, "sample", card, REVIEWED)["review"], "missing")
            self.assertIn("review", self.op("status")["remaining_holds"])

    def test_thread_history_is_bounded_and_invalid_receipts_revoke_clearance(self):
        card = plan(FACTS, SESSION, MODELS, [], CFG)
        for value in ("raw-thread", "B"*64, None, 1, [], {}):
            self.assertTrue(self.select(card, "owner")["allowed"])
            with self.assertRaisesRegex(ValueError, "thread digest"):
                self.select(card, "owner", owner_thread_digest=value)
            self.assertIsNone(self.op("status")["owner_scope"])
        for index in range(8):
            self.assertTrue(self.select(card, "owner", owner_thread_digest=f"{index:064x}")["allowed"])
        self.assertTrue(self.select(card, "owner", owner_thread_digest="0"*64)["allowed"])
        with self.assertRaisesRegex(ValueError, "history is full"):
            self.select(card, "owner", owner_thread_digest="9"*64)
        self.assertIsNone(self.op("status")["owner_scope"])

    def test_concurrent_single_packet_cards_cannot_overlap_even_on_first_use(self):
        barrier = Barrier(2)

        def reserve(name):
            card = plan(FACTS, SERIAL, MODELS, [dict(PACKETS[0], id=name)], CFG)
            self.assertEqual(card["execution"]["path"], "delegate")
            barrier.wait(timeout=10)
            return self.select(card, name, SERIAL, launch_id=name)

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(reserve, ["front", "server"]))
        self.assertEqual(sum(row["allowed"] for row in results), 1)
        refused = next(row for row in results if not row["allowed"])
        self.assertIn("worker_scope_conflict", refused["stop_reasons"])
        self.assertNotIn("spawn_settings", refused)
        self.assertNotIn("worker_brief", refused)
        self.assertEqual(self.op("status")["active"], 1)

    def test_only_workers_from_the_same_verified_parallel_plan_can_overlap(self):
        first = plan(FACTS, SESSION, MODELS, PACKETS, CFG, now=int(time.time()) - 1)
        second = plan(FACTS, SESSION, MODELS, [dict(PACKETS[0], id="rework"),
                      dict(PACKETS[1], id="tests", paths=["tests/test.py"])], CFG)
        for card in (first, second):
            self.assertEqual(card["execution"]["path"], "parallel")
        self.assertTrue(self.select(first, "api", launch_id="api")["allowed"])
        self.assertFalse(self.select(second, "rework", launch_id="other")["allowed"])
        refreshed = plan(FACTS, SESSION, MODELS, PACKETS, CFG)
        self.assertNotEqual(first["card_id"], refreshed["card_id"])
        self.assertTrue(self.select(refreshed, "ui", launch_id="ui")["allowed"])
        report = self.op("status")
        self.assertEqual(report["active"], 2)
        self.assertNotIn("src/api.py", json.dumps(report))

    def test_unbound_worker_cannot_jointly_run_with_a_card_worker_in_either_order(self):
        card = plan(FACTS, SESSION, MODELS, PACKETS, CFG)
        def unbound():
            return self.op("reserve", launch_id="manual", stage="worker",
                           assignment="manual", requested=SESSION["active"], card_id=card["card_id"])

        def bound():
            return self.select(card, "api", launch_id="worker")

        for a, b in ((unbound, bound), (bound, unbound)):
            with self.subTest(first=a.__name__):
                self.root = self.root.with_name(a.__name__)
                self.assertTrue(a()["allowed"])
                self.assertFalse(b()["allowed"])
                self.assertEqual(self.op("status")["calls"], 1)

    def test_owner_and_a_different_worker_plan_cannot_overlap_in_either_order(self):
        delegated = plan(FACTS, SERIAL, MODELS, PACKETS[:1], CFG)
        direct = plan(FACTS, SERIAL, MODELS, PACKETS, CFG)
        self.assertEqual(direct["execution"]["path"], "direct")
        self.assertTrue(self.select(delegated, "api", SERIAL, launch_id="w")["allowed"])
        self.assertIn("worker_active", self.select(direct, "owner", SERIAL)["stop_reasons"])
        self.settle("w")
        self.assertTrue(self.select(direct, "owner", SERIAL)["allowed"])
        denied = self.select(delegated, "api", SERIAL, launch_id="w2")
        self.assertIn("owner_scope_conflict", denied["stop_reasons"])
        self.assertEqual(self.op("status")["observed"]["microcredits"], 7)

    def test_mandatory_review_cannot_consume_its_only_slot_before_implementation(self):
        card = plan(RISK, SESSION, MODELS, [dict(PACKETS[0], work="integration")], CFG)
        self.assertTrue(self.select(card, "owner", **HOLD, limits={"max_retries": 0})["allowed"])
        early = self.select(card, "review", **REVIEW)
        self.assertFalse(early["allowed"])
        self.assertIn("implementation_outstanding", early["stop_reasons"])
        self.assertNotIn("spawn_settings", early)
        self.assertEqual(self.op("status")["calls"], 0)
        self.assertEqual(self.op("status")["remaining_holds"], HOLD["holds"])
        self.assertTrue(self.select(card, "api", launch_id="implementation")["allowed"])
        self.settle("implementation")
        self.assertTrue(self.select(card, "review", **REVIEW)["allowed"])
        self.settle("review")
        self.assertEqual(outcome(self.root, "sample", card, REVIEWED)["outcome"], "accepted")

    def test_all_parallel_workers_must_complete_and_a_raw_review_cannot_spend_the_hold(self):
        card = plan(RISK, SESSION, MODELS, [dict(p, work="integration") for p in PACKETS], CFG)
        self.assertEqual(card["execution"]["path"], "parallel")
        self.assertTrue(self.select(card, "owner", **HOLD)["allowed"])
        self.assertTrue(self.select(card, "api", launch_id="w")["allowed"])
        self.settle("w")
        raw = self.op("reserve", stage="review", assignment="review", card_id=card["card_id"],
                      requested=SESSION["active"], **REVIEW)
        self.assertFalse(raw["allowed"])
        self.assertIn("review_scope_required", raw["stop_reasons"])
        self.assertFalse(self.select(card, "review", **REVIEW)["allowed"])
        self.assertTrue(self.select(card, "ui", launch_id="w2")["allowed"])
        self.settle("w2")
        self.assertTrue(self.select(card, "review", **REVIEW)["allowed"])

    def test_raw_check_cannot_take_a_card_hold_after_clearance_is_withdrawn(self):
        card = plan(RISK, SESSION, MODELS, [dict(PACKETS[0], work="integration")], CFG)
        self.assertTrue(self.select(card, "owner", **HOLD, limits={"max_retries": 0})["allowed"])
        with self.assertRaises(ValueError):
            self.select(card, "owner", dict(SESSION, writable=False))
        raw = self.op("reserve", stage="review", assignment="review", requested=SESSION["active"], **REVIEW)
        self.assertFalse(raw["allowed"])
        self.assertEqual(self.op("status")["calls"], 0)
        self.assertTrue(self.select(card, "owner")["allowed"])
        self.assertTrue(self.select(card, "api", launch_id="w")["allowed"])

    def test_paid_verification_waits_for_planned_implementation_before_spending_the_hold(self):
        card = plan(RISK, SESSION, MODELS, [dict(PACKETS[0], work="integration")], CFG)
        holds = dict(verification=dict(calls=1), review=dict(calls=1))
        self.assertTrue(self.select(card, "owner", holds=holds, limits={"max_retries": 0})["allowed"])
        check = dict(stage="verification", assignment="verify", launch_id="v", requested=SESSION["active"])
        self.assertFalse(self.op("reserve", **check)["allowed"])
        self.assertEqual(self.op("status")["remaining_holds"], holds)
        self.assertTrue(self.select(card, "api", launch_id="w")["allowed"])
        self.settle("w")
        self.assertTrue(self.op("reserve", **check)["allowed"])
        self.settle("v")
        self.assertTrue(self.select(card, "review", **REVIEW)["allowed"])

    def test_worker_only_plan_preserves_verification_for_the_complete_assignment(self):
        session = dict(SESSION, launches=8)
        card = plan(FACTS, session, MODELS, PACKETS, CFG)
        smaller = plan(FACTS, session, MODELS, [PACKETS[0]], CFG)
        policy = dict(holds=dict(verification=dict(calls=1)), limits={"max_retries": 0})
        check = dict(stage="verification", assignment="verify", launch_id="v", requested=session["active"])
        root = self.root
        for preinitialised in (True, False):
            with self.subTest(preinitialised=preinitialised):
                self.root = root.parent / str(preinitialised)
                if preinitialised:
                    self.assertTrue(self.op("init", **policy)["allowed"])
                self.assertTrue(self.select(card, "api", session, launch_id="first",
                                            **({} if preinitialised else policy))["allowed"])
                self.settle("first")
                denied = self.op("reserve", **check)
                self.assertIn("implementation_outstanding", denied["stop_reasons"])
                self.assertFalse(denied["allowed"])
                self.assertFalse(self.select(smaller, "api", session, launch_id="other")["allowed"])
                self.assertEqual(self.op("status")["remaining_holds"], policy["holds"])
                self.assertTrue(self.select(card, "ui", session, launch_id="second")["allowed"])
                self.settle("second")
                self.assertTrue(self.op("reserve", **check)["allowed"])
                self.settle("v")
                self.assertEqual(outcome(self.root, "sample", card, PROOF)["outcome"], "accepted")

    def test_advice_and_partial_delegation_leave_owner_work_pending_before_verification(self):
        root = self.root
        for mode, packets in (("auto", [dict(PACKETS[0], work="diagnosis", paths=[])]),
                              ("economy", PACKETS)):
            with self.subTest(mode=mode):
                self.root = root.parent / mode
                session = dict(SESSION, launches=8, operating_mode=mode)
                card = plan(FACTS, session, MODELS, packets, CFG)
                self.assertTrue(card["owner_assignments"])
                self.assertTrue(self.select(card, "api", session, launch_id="worker",
                                            holds=dict(verification=dict(calls=1)),
                                            limits=dict(max_retries=0, hard_cap_required=True),
                                            hard_cap_confirmed=True)["allowed"])
                self.settle("worker")
                check = dict(stage="verification", assignment="verify", launch_id="check",
                             requested=session["active"], hard_cap_confirmed=True)
                self.assertIn("owner_preflight_missing", self.op("reserve", **check)["stop_reasons"])
                self.assertIn("hard_cap_unconfirmed", self.select(card, "owner", session)["stop_reasons"])
                self.assertIn("owner_preflight_missing", self.op("reserve", **check)["stop_reasons"])
                self.assertEqual(self.op("status")["calls"], 1)
                self.assertTrue(self.select(card, "owner", session, hard_cap_confirmed=True)["allowed"])
                self.assertTrue(self.op("reserve", **check)["allowed"])
                self.settle("check")
                self.assertEqual(outcome(self.root, "sample", card, PROOF)["outcome"], "accepted")

    def test_later_worker_requires_a_new_review_even_when_the_host_replays_old_proof(self):
        session = dict(SESSION, launches=4)
        card = plan(RISK, session, MODELS, [dict(PACKETS[0], work="integration")], CFG)
        self.assertTrue(self.select(card, "owner", session, **HOLD)["allowed"])
        self.assertTrue(self.select(card, "api", session, launch_id="initial")["allowed"])
        self.settle("initial")
        self.assertTrue(self.select(card, "review", session, **REVIEW)["allowed"])
        self.settle("review")
        self.assertTrue(self.select(card, "api", session, launch_id="rework")["allowed"])
        self.settle("rework")
        result = outcome(self.root, "sample", card, REVIEWED)
        self.assertEqual(result["outcome"], "awaiting_review")
        self.assertEqual(result["review"], "missing")
        self.assertTrue(self.select(card, "review", session, **dict(REVIEW, launch_id="fresh"))["allowed"])

    def test_legacy_advisory_only_card_for_an_edit_still_requires_owner_clearance(self):
        packet = dict(PACKETS[0], paths=[], work="diagnosis")
        card = plan(FACTS, SESSION, MODELS, [packet], CFG)
        self.assertFalse(card["assignments"][0]["write"])
        self.assertTrue(self.select(card, "api", launch_id="advice")["allowed"])
        self.settle("advice")
        legacy = dict(card, owner_assignments=[])
        legacy.pop("card_id")
        legacy["card_id"] = digest(legacy)
        result = outcome(self.root, "sample", legacy, PROOF)
        self.assertEqual(result["outcome"], "blocked")
        self.assertTrue(result["owner_preflight_missing"])
        self.assertTrue(self.select(card, "owner")["allowed"])
        self.assertEqual(outcome(self.root, "sample", card, PROOF)["outcome"], "accepted")

    def test_only_latest_success_for_matching_worker_scope_permits_review(self):
        packet = dict(PACKETS[0], work="integration")
        card = plan(RISK, SESSION, MODELS, [packet], CFG)
        changed = plan(RISK, SESSION, MODELS, [dict(packet, paths=["src/other.py"])], CFG)
        self.assertTrue(self.select(card, "owner", **HOLD)["allowed"])
        self.assertTrue(self.select(card, "api", launch_id="w")["allowed"])
        self.settle("w")
        self.assertTrue(self.select(changed, "owner")["allowed"])
        self.assertFalse(self.select(changed, "review", **REVIEW)["allowed"])
        self.assertTrue(self.select(card, "owner")["allowed"])
        self.assertTrue(self.select(card, "api", launch_id="retry")["allowed"])
        self.settle("retry", "failed")
        self.assertFalse(self.select(card, "review", **REVIEW)["allowed"])
        self.assertEqual(self.op("status")["calls"], 2)
        self.assertEqual(self.op("status")["remaining_holds"], HOLD["holds"])

    def test_successful_worker_retry_permits_review_and_keeps_failed_spend(self):
        card = plan(RISK, SESSION, MODELS, [dict(PACKETS[0], work="integration")], CFG)
        self.assertTrue(self.select(card, "owner", **HOLD)["allowed"])
        self.assertTrue(self.select(card, "api", launch_id="initial")["allowed"])
        self.settle("initial", "failed")
        self.assertFalse(self.select(card, "review", **REVIEW)["allowed"])
        self.assertTrue(self.select(card, "api", launch_id="retry")["allowed"])
        self.settle("retry")
        self.assertTrue(self.select(card, "review", **REVIEW)["allowed"])
        self.settle("review")
        result = outcome(self.root, "sample", card, REVIEWED)
        self.assertEqual(result["outcome"], "accepted")
        self.assertEqual(result["observed"]["microcredits"], 21)

    def test_cli_host_input_error_invalidates_only_a_matching_owner_preflight(self):
        def save(name, data):
            path = self.root.parent / (name + ".json")
            path.write_text(json.dumps(data))
            return str(path)

        def cli(*args, status=0):
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main([*args, "--json"])
            self.assertEqual(rc, status, buf.getvalue())
            return json.loads(buf.getvalue())["data"]

        with patch.dict(os.environ, {"CODEX_HOME": str(self.root.parent)}):
            host = ["--host-models", save("models", MODELS), "--session", save("session", SESSION)]
            card = cli("orchestrate", "--v3", "--known-area", "--acceptance-criteria",
                       "--risk-assessment", "normal", "--objective", "Fix heading", *host)["route_card"]
            owner = ["select", "--task", "sample", "--assignment", "owner",
                     "--request", save("request", {}), *host, "--card"]
            original = save("card", card)
            assess = ["usage", "outcome", "--task", "sample", "--card", original,
                      "--request", save("proof", PROOF)]
            self.assertTrue(cli(*owner, original)["allowed"])
            save("session", dict(SESSION, writable=False))
            save("models", dict(data=[], nextCursor=None))
            cli(*owner, save("tampered", dict(card, task="another")), status=2)
            self.assertEqual(cli(*assess)["outcome"], "accepted")
            cli(*owner, original, status=2)
            denied = cli(*assess)
            self.assertTrue(denied["owner_preflight_missing"])
            self.assertEqual(denied["outcome"], "blocked")
