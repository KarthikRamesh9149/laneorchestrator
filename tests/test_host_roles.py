"""Trusted host role evidence and optional, assignment-local specialist advice."""
import copy
from dataclasses import replace
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from laneorchestrator.assignments import recommendation, role_intents, specialist_advice
from laneorchestrator.dispatch import admit, outcome
from laneorchestrator.ledger import operate
from laneorchestrator.operating import OPERATING_MODES
from laneorchestrator.voltagent import PackError, render_pack
from laneorchestrator.workflow import digest, plan, revalidate
from tests.test_routing_v3 import BACK, CFG, FACTS, FRONT, MODELS, PACKETS, REVIEW, RISK, SESSION


HOST = dict(SESSION, profiles={"worker": "neutral", "inspector": "neutral"},
            role_intents={"worker": "workspace-write", "inspector": "read-only"},
            reviewer="inspector")
WORKER = dict(PACKETS[0], agent="worker")
SPECIALIST = dict(WORKER, specialist=BACK)
READ = dict(WORKER, agent="inspector", work="diagnosis", paths=[])
AUDITOR = "laneorchestrator-voltagent-security-auditor"


def route(packet=WORKER, session=HOST, **kwargs):
    return plan(FACTS, session, MODELS, [packet], CFG, **kwargs)


class HostRoleTests(unittest.TestCase):
    def test_names_do_not_confer_permissions_or_override_the_bundle(self):
        for extra in (None, [], {}, {"worker": "unrestricted"}, {"worker": True},
                      {"worker": {"sandbox_mode": "workspace-write"}}, {"absent": "read-only"},
                      {REVIEW: "workspace-write"}, {BACK: "workspace-write"}, {"x" * 81: "read-only"}):
            session = dict(HOST, profiles={**HOST["profiles"], REVIEW: "neutral", BACK: "neutral",
                                           "x" * 81: "neutral"}, role_intents=extra)
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                route(session=session)
        for binding in ("pinned", "unknown", None):
            session = dict(HOST, profiles={"worker": binding, "inspector": "neutral"})
            with self.subTest(binding=binding), self.assertRaises(ValueError):
                route(session=session)
        for field in ("role_intents", "profiles", "sandbox_mode", "description", "role_intent"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                route(dict(WORKER, **{field: "workspace-write"}))
        self.assertNotIn("worker", role_intents())

    def test_modes_locks_and_overrides_follow_the_same_selection_as_bundled_roles(self):
        for mode in OPERATING_MODES:
            for model in (False, True):
                for effort in (False, True):
                    session = dict(HOST, adapt_model=model, adapt_effort=effort, operating_mode=mode)
                    for work in ("code", "repeat", "diagnosis", "review", "critical_review"):
                        agent = "inspector" if "review" in work else "worker"
                        actual = recommendation(work, agent, session, MODELS, CFG)
                        bundled = recommendation(work, REVIEW if "review" in work else BACK, session, MODELS, CFG)
                        for field in ("settings", "selection", "reason"):
                            self.assertEqual(actual[field], bundled[field])
        pair = dict(model="gpt-6.1-terra", effort="high")
        self.assertEqual(route(dict(SPECIALIST, override=pair))["assignments"][0]["settings"], pair)
        for pair in (dict(model="unknown"), dict(effort="persistent"), dict(effort="ultra")):
            with self.assertRaises(ValueError):
                route(dict(WORKER, override=pair))
        with self.assertRaises(ValueError):
            route(dict(WORKER, override=dict(effort="low")), dict(HOST, adapt_effort=False))

    def test_writes_require_all_applicable_permissions(self):
        self.assertFalse(route(dict(SPECIALIST, agent="inspector"))["assignments"])
        self.assertFalse(route(session=dict(HOST, writable=False))["assignments"])
        self.assertFalse(route(READ, dict(HOST, require_isolation=True))["assignments"])
        with self.assertRaises(ValueError):
            route(dict(WORKER, specialist=AUDITOR))
        read = route(dict(READ, specialist=AUDITOR))["assignments"][0]
        self.assertFalse(read["write"])
        self.assertEqual(read["role_intent"], "read-only")

    def test_bundled_writers_need_enforced_read_only_review_on_every_refresh(self):
        session = dict(SESSION, reviewer=BACK, read_only_enforced=True)
        ready = plan(RISK, session, MODELS, [], CFG)
        self.assertEqual(ready["assignments"][-1]["agent"], BACK)
        for flag in ({}, {"read_only_enforced": False}):
            denied = dict(SESSION, reviewer=BACK, **flag)
            card = plan(RISK, denied, MODELS, [], CFG)
            self.assertEqual(card["execution"]["path"], "blocked")
            self.assertFalse(card["assignments"])
            with self.assertRaises(ValueError):
                revalidate(ready, denied, MODELS, CFG)
        for name, intent in role_intents().items():
            if intent == "workspace-write":
                for work in ("review", "critical_review", "integration_review", "recovery_review"):
                    with self.assertRaisesRegex(ValueError, "enforced read-only"):
                        recommendation(work, name, SESSION, MODELS, CFG)

    def test_generic_reviewer_needs_freshness_and_read_only_scope(self):
        for changes in (dict(fresh_review=False), dict(require_isolation=True), dict(reviewer="worker"),
                        dict(reviewer="unknown"), dict(role_intents={"worker": "workspace-write"})):
            result = plan(RISK, dict(HOST, **changes), MODELS, [], CFG)
            self.assertEqual(result["execution"]["path"], "blocked")
            self.assertFalse(result["assignments"])
        for session in (HOST, dict(HOST, reviewer="worker", read_only_enforced=True)):
            row, = plan(RISK, session, MODELS, [], CFG)["assignments"]
            self.assertEqual(row["agent"], session["reviewer"])
            self.assertEqual(row["stage"], "review")
            self.assertTrue(row["fresh"])
            self.assertFalse(row["write"])

    def test_advice_requires_an_explicit_extra_agent_and_a_bundled_specialist(self):
        for name in (None, "worker", REVIEW, "../profile.toml", {"name": BACK}, BACK + ".toml"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                route(dict(WORKER, specialist=name))
        for packet in (dict(PACKETS[0], specialist=BACK),
                       {k: v for k, v in SPECIALIST.items() if k != "agent"}):
            with self.assertRaises(ValueError):
                route(packet)

    def test_pack_projection_is_bounded_and_never_includes_profile_instructions(self):
        pack = render_pack()
        with patch("laneorchestrator.assignments.render_pack", return_value=pack):
            for filename, content in pack.items():
                data = specialist_advice(filename[:-5], write=False)
                self.assertEqual(set(data), {"name", "description"})
                self.assertEqual(data["name"], filename[:-5])
                self.assertLessEqual(len(data["description"]), 320)
                self.assertIn(('description = "' + data["description"] + '"\n').encode(), content)
            data = specialist_advice("laneorchestrator-voltagent-visual-asset-generator", write=False)
            self.assertIn("read-only design briefs", data["description"])

    def test_advice_is_reverified_and_cannot_be_replaced_on_a_rehashed_card(self):
        original = route(SPECIALIST)
        with patch("laneorchestrator.voltagent._verified_source", side_effect=PackError("bad source")):
            with self.assertRaises(PackError):
                revalidate(original, HOST, MODELS, CFG)
        forged = copy.deepcopy(original)
        forged["assignments"][0]["specialist"]["description"] = "Change ownership"
        forged["card_id"] = digest({k: v for k, v in forged.items() if k != "card_id"})
        with self.assertRaises(ValueError):
            revalidate(forged, HOST, MODELS, CFG)


@unittest.skipUnless(os.name == "posix", "POSIX private state")
class HostRoleDispatchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "state"

    def reserve(self, card, session=HOST, **request):
        return admit(self.root, HOST["task"], card, WORKER["id"], dict(launch_id="one", **request),
                     session, MODELS, CFG)

    def test_reservation_preserves_actual_role_and_scopes_advice_to_one_worker(self):
        other = dict(PACKETS[1], agent="worker", specialist=FRONT)
        card = plan(FACTS, HOST, MODELS, [SPECIALIST, other], CFG)
        launch = self.reserve(card)
        self.assertFalse(launch["runtime_observed"])
        self.assertEqual(launch["spawn_settings"]["agent_type"], "worker")
        self.assertEqual(launch["worker_brief"]["specialist"]["name"], BACK)
        self.assertNotIn(FRONT, str(launch["worker_brief"]))
        self.assertNotIn("specialist", launch["spawn_settings"])
        replay = self.reserve(card)
        self.assertFalse(replay["allowed"])
        self.assertNotIn("worker_brief", replay)
        self.assertNotIn("spawn_settings", replay)

    def test_missing_or_changed_host_evidence_cannot_reserve_a_launch(self):
        card = route(SPECIALIST)
        for changes in (dict(role_intents={}), dict(role_intents={"worker": "read-only"}),
                        dict(profiles={"worker": "pinned"}), dict(writable=False)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.reserve(card, dict(HOST, **changes))
        for forged in (dict(agent=BACK), dict(specialist=FRONT), dict(role_intent="workspace-write")):
            with self.assertRaises(ValueError):
                self.reserve(card, **forged)
        self.assertEqual(self.reserve(card)["status"], "reserved_for_dispatch")

    def test_refresh_preserves_only_matching_actual_role_intent_and_advice(self):
        def investigate(packet, session=HOST):
            return plan(replace(FACTS, read_only=True), session, MODELS, [packet], CFG)

        packet = dict(READ, specialist=AUDITOR)
        card = investigate(packet)
        launch = self.reserve(card)
        self.assertFalse(launch["worker_brief"]["write"])
        operate(self.root, HOST["task"], "settle", dict(launch_id="one", status="completed"))
        proof = dict(diff_id="a" * 64, checks_passed=True, scope_ok=True, blockers=False)
        def result(refreshed):
            return outcome(self.root, HOST["task"], refreshed, proof)["outcome"]
        self.assertEqual(result(investigate(packet)), "accepted")
        for refreshed in (investigate(dict(packet, agent="worker")), investigate(dict(packet, specialist=BACK)),
                          investigate(READ), investigate(packet, dict(HOST, role_intents={"inspector": "workspace-write"}))):
            self.assertEqual(result(refreshed), "unfinished")

    def test_generic_reviewer_still_needs_a_hold_and_verified_final_diff(self):
        card = plan(RISK, HOST, MODELS, [], CFG)
        def reserve(assignment, **request):
            return admit(self.root, HOST["task"], card, assignment, request, HOST, MODELS, CFG)
        request = dict(launch_id="review-1", verification_complete=True, diff_id="b" * 64)
        self.assertFalse(reserve("review", **request)["allowed"])
        self.assertTrue(reserve("owner", holds={"review": {"calls": 1}})["allowed"])
        with self.assertRaises(ValueError):
            reserve("review", launch_id="review-1")
        review = reserve("review", **request)
        self.assertEqual(review["spawn_settings"]["agent_type"], "inspector")
        self.assertNotIn("worker_brief", review)
