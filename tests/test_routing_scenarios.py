"""Additional offline v3 contracts, with expected answers withheld from the planner.

Run with python3 -m unittest tests.test_routing_scenarios. Every case has its
own test ID. Only local ledger scenarios need POSIX. No network or model calls.
"""
from __future__ import annotations

from collections import Counter
import copy
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest

from laneorchestrator.config import DEFAULT_ROLES, parse_config_bytes
from laneorchestrator.dispatch import admit, outcome
from laneorchestrator.ledger import operate
from laneorchestrator.models import EffectiveConfig
from laneorchestrator.routing import RouteFacts, workflow_risk_signals
from laneorchestrator.workflow import owner_summary, plan, revalidate


BENCHMARKS = Path(__file__).resolve().parents[1] / "benchmarks"
RAW = (BENCHMARKS / "routing-additional-v1.json").read_bytes().replace(b"\r\n", b"\n")
CORPUS = parse_config_bytes(RAW)
FIXTURES = CORPUS["fixtures"]
DIFF = "a" * 64
PROOF = dict(diff_id=DIFF, checks_passed=True, scope_ok=True, blockers=False)


def inputs(case):
    """Materialise the synthetic host. The expected decision is never an input."""
    facts = RouteFacts(case["objective"], **case["facts"])
    config = EffectiveConfig(2, DEFAULT_ROLES, "fixture", case.get("preset", "astra-adaptive"))
    packets = copy.deepcopy(case.get("packets", []))
    fixture = case.get("fixture", "standard")
    if fixture == "solo":
        return facts, {}, {}, packets, config
    session = copy.deepcopy(FIXTURES["session"])
    if fixture == "unspecified":
        session.pop("adapt_model")
        session.pop("adapt_effort")
    elif fixture != "standard":
        raise ValueError("unknown fixture")
    session["task"] = "project-" + case["id"]
    session["profiles"] = {p["agent"]: case.get("profile", "neutral") for p in packets}
    session["profiles"][FIXTURES["reviewer"]] = case.get("review_profile", "neutral")
    session.update(case.get("session", {}))
    models = copy.deepcopy(case.get("models", FIXTURES["models"]))
    return facts, session, models, packets, config


class ObjectiveIntegrityTests(unittest.TestCase):
    def test_reuse_the_approved_objective_without_adding_or_removing_risks(self):
        config = EffectiveConfig(2, DEFAULT_ROLES, "defaults")
        change = "Calculate the latest revision per item, leaving the list unchanged."
        facts = RouteFacts(change, True, True, 1, "normal")
        self.assertEqual(owner_summary(facts, config)["path"], "direct")
        for clause in ("No deletion.", "Also purge older versions.", "Apply the database changes."):
            with self.subTest(clause=clause):
                stated = RouteFacts(change + " " + clause, True, True, 1, "normal")
                self.assertEqual(owner_summary(stated, config)["path"], "blocked")
        required = RouteFacts(change, True, True, 1, "normal", require_review=True)
        self.assertEqual(owner_summary(required, config)["path"], "blocked")
        skill = (BENCHMARKS.parent / "skills/laneorchestrator/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Preserve the user's objective", skill)
        self.assertIn("Keep every real risk and constraint", skill)
        self.assertIn("Never retry with reworded facts", skill)


class CorpusIntegrityTests(unittest.TestCase):
    def test_frozen_inputs_and_labels_are_complete(self):
        # Changing a label requires an explicit explanation and a new digest.
        self.assertEqual(hashlib.sha256(RAW).hexdigest(),
                         "4a1a662dcbb321d3769fedef444d0225afef1b9b076061935f710064adb68725")
        self.assertEqual(CORPUS["schema_version"], 1)
        cases = CORPUS["cases"]
        self.assertEqual([case["id"] for case in cases],
                         [f"{prefix}{i:03d}" for prefix, size in (("N", 200), ("X", 100))
                          for i in range(1, size + 1)])
        for rows, count in ((cases[:200], 20), (cases[200:], 10)):
            categories = Counter(case["category"] for case in rows)
            self.assertEqual(len(categories), count)
            self.assertEqual(set(categories.values()), {10})
        prior = set()
        for filename in ("astra-use-cases-v1.json", "astra-edge-cases-v1.json"):
            previous = json.loads((BENCHMARKS / filename).read_text(encoding="utf-8"))
            prior.update(item["objective"].casefold() for item in previous["cases"])
        self.assertFalse(prior.intersection(row["objective"].casefold() for row in cases))
        for key in ("objective", "context"):
            self.assertEqual(len({row[key].strip().casefold() for row in cases if row[key].strip()}), 300)
        self.assertEqual(Counter(c["event"]["type"] for c in cases if "event" in c),
                         dict(replay=10, admission=10, outcome=10, review=6, isolation=4))
        for case in cases:
            with self.subTest(id=case["id"]):
                expected = case["expected"]
                if "error" in expected:
                    self.assertEqual(set(expected), {"error"})
                    self.assertTrue(expected["error"])
                    continue
                self.assertIn(expected["path"], ("direct", "investigate", "delegate", "parallel", "blocked"))
                self.assertIn(expected["review"], ("none", "future", "required"))
                self.assertIs(type(expected["investigation_only"]), bool)
                self.assertIn(expected["operating_mode"], ("auto", "economy", "quality", "fast"))
                self.assertIsInstance(expected["assignments"], list)


class ContextControlTests(unittest.TestCase):
    def test_explicit_invariants_differ_from_modifying_protected_records(self):
        config = EffectiveConfig(2, DEFAULT_ROLES, "fixture")
        for task in (
            "Fix grouping, preserving audit history, comments and state.",
            "Adjust the summary. Preserve the existing audit history.",
            "Calculate the total duration, preserving state, audit history and errors.",
            "Improve the chart without changing the audit history.",
        ):
            with self.subTest(task=task):
                self.assertFalse(workflow_risk_signals(task, bounded=True))
                self.assertIn("audit", workflow_risk_signals(task))
                self.assertIn("unchanged audit history", owner_summary(
                    RouteFacts(task, True, True, 1, "normal"), config)["checks"])
                self.assertEqual(owner_summary(RouteFacts(task, True, True, 2, "normal"), config)["path"],
                                 "blocked")
                self.assertEqual(owner_summary(RouteFacts(task, True, True, 1, "normal"), config)["path"],
                                 "direct")
                for risk, review in (("high", False), ("normal", True)):
                    facts = RouteFacts(task, True, True, 1, risk, require_review=review)
                    self.assertEqual(owner_summary(facts, config)["path"], "blocked")
                fact = RouteFacts(task, True, True, 1, "normal", read_only=True)
                self.assertEqual(owner_summary(fact, config)["path"], "investigate")

    def test_a_preservation_clause_cannot_mask_an_operation_or_second_target(self):
        for task in (
            "Rewrite audit history, preserving audit history.",
            "Stop preserving audit history.",
            "Disable recording, preserving audit history.",
            "Rotate logs, preserving audit history.",
            "Fix grouping, preserving audit history only for staff.",
            "Fix grouping, preserving audit history, then clear it.",
            "Fix grouping, preserving audit history. Overwrite it.",
            "Fix grouping, preserving audit history and truncate it.",
            "Fix grouping, preserving audit history. Change auditTrail().",
            "Fix grouping, preserving audit history. Change a\u200budit records.",
            "Fix grouping: do not preserve audit history.",
            "Change an auditHistory index.",
            "Improve the summary, preserving audit history and change records.",
            "Fix grouping, preserving audit history, audit history.",
            "Fix grouping without changing audit history except on write.",
            "Adjust the chart. Do something else. Preserve audit history.",
            "Fix grouping, preserving audit history; prune old rows.",
        ):
            with self.subTest(task=task):
                self.assertIn("audit", workflow_risk_signals(task, bounded=True))
        self.assertIn("payment", workflow_risk_signals("Change payment totals, preserving audit history."))

    def test_format_characters_cannot_hide_identifiers_or_second_operations(self):
        for term, identifier in (("privacy settings", "privacy\u200bSettings"),
                                 ("account balances", "account\u2060Balances"),
                                 ("access rules", "access\ufeffRules"),
                                 ("refresh token", "refresh\u200eToken"),
                                 ("api key", "API\u200dKey")):
            with self.subTest(identifier=identifier):
                self.assertIn(term, workflow_risk_signals("Change " + identifier))
        mixed = "Round the number and restore the sign. Then run archive\u200bRestore()."
        self.assertIn("restore", workflow_risk_signals(mixed))

    def test_host_setting_qualifier_preserves_authentication_and_mixed_changes(self):
        for text, signal in (
            ("Expire a session with an explicit effort denial", "session"),
            ("Change ordering under a session with an explicit effort denial and reset the session", "session"),
            ("Remove the userSession under a host session with a model lock", "session"),
            ("Revoke guest access under a session with an effort restriction", "session"),
            ("Invalidate the sEssIon under a session with a model lock", "session"),
            ("Rotate credentials in a session with an effort restriction", "credentials"),
            ("Change login behaviour within the current session with a model lock", "login"),
            ("Grant access under a session with an explicit effort denial", "grant access"),
            ("Disable the session cookie in the request handler", "session cookie"),
            ("Revoke write permission for the task owner", "permission"),
            ("Reopen a task card after the user revoked write permission on a private file", "permission"),
            ("Reopen a task card after the user revoked write permission and change authentication", "permission"),
            ("Revalidate the routing decision after the host removed edit permission. Grant access.", "permission"),
        ):
            with self.subTest(text=text):
                self.assertIn(signal, workflow_risk_signals(text))
                facts = RouteFacts(text, True, True, 1, "normal")
                self.assertEqual(owner_summary(facts, EffectiveConfig(2, DEFAULT_ROLES, "fixture"))["path"],
                                 "blocked")

    def test_disambiguation_never_grants_write_authority_or_waives_mandatory_review(self):
        config = EffectiveConfig(2, DEFAULT_ROLES, "fixture")
        for text in ("Adjust the sort order under a host session with a reasoning effort lock",
                     "Recheck the saved routing decision after the operator withdrew edit permission"):
            self.assertFalse(workflow_risk_signals(text))
            facts = RouteFacts(text, True, True, 1, "normal")
            result = plan(facts, {"writable": False}, {}, [], config)
            self.assertEqual(result["execution"]["path"], "blocked")
            for risk, required in (("high", False), ("low", True)):
                guarded = RouteFacts(text, True, True, 1, risk, require_review=required)
                summary = owner_summary(guarded, config)
                self.assertEqual(summary["path"], "blocked")
                self.assertTrue(summary["independent_review_required"])


class RoutingScenarioTests(unittest.TestCase):
    def check_case(self, case):
        facts, session, models, packets, config = inputs(case)
        event = case.get("event")
        request = dict(mode=case.get("mode"), user_preference=case.get("user_preference"))
        expected = case["expected"]
        if "error" in expected:
            with self.assertRaises(ValueError) as failure:
                plan(facts, session, models, packets, config, **request)
            self.assertIn(expected["error"], str(failure.exception))
            return

        card = plan(facts, session, models, packets, config, **request)
        execution, verification = card["execution"], card["verification"]
        self.assertEqual(execution["path"], expected["path"])
        self.assertIs(execution["investigation_only"], expected["investigation_only"])
        self.assertEqual(card["operating_mode"], expected["operating_mode"])
        self.assertIs(verification["future_review"], expected["review"] == "future")
        self.assertIs(verification["independent_review_required"], expected["review"] == "required")
        self.assertIs(execution["reserve_before_edit"], any(a["id"] == "review" for a in expected["assignments"]))
        self.assertEqual(execution["status"], "not_dispatched")
        self.assertIs(execution["runtime_observed"], False)
        self.assertNotIn("spawn_settings", card)
        self.assertEqual([dict(id=row["id"], **row["settings"]) for row in card["assignments"]],
                         expected["assignments"])
        for row in card["assignments"]:
            self.assertIs(row["runtime_observed"], False)
            self.assertNotIn(row["settings"]["effort"], ("ultra", "persistent"))
            for field, locked in card["locks"].items():
                if locked:
                    self.assertEqual(row["settings"][field], session["active"][field])
            if row["id"] == "review":
                self.assertEqual(row["stage"], "review")
                self.assertTrue(row["fresh"])
                self.assertFalse(row["write"])
                self.assertEqual(row["paths"], [])
            else:
                packet = next(p for p in packets if p["id"] == row["id"])
                self.assertEqual(row["agent"], packet["agent"])
                self.assertEqual(row["work"], packet["work"])
                self.assertEqual(row["paths"], packet.get("paths", []))
                self.assertEqual(row["checks"], packet["checks"])
                self.assertEqual(row["write"], bool(row["paths"]))
            if expected["investigation_only"]:
                self.assertFalse(row["write"])
        if expected["investigation_only"]:
            self.assertIn("no edits", verification["checks"])
        if "locks" in expected:
            self.assertEqual(card["locks"], expected["locks"])
        if "owners" in expected:
            self.assertEqual(card["owner_assignments"], expected["owners"])
        if "signal" in expected:
            self.assertIn(expected["signal"], card["risk_signals"])
        if "provenance" in expected:
            self.assertEqual(card["capabilities"]["source"], expected["provenance"])
        if "reason" in expected:
            self.assertIn(expected["reason"], " ".join(execution["reasons"]))
        for check in expected.get("checks", []):
            self.assertIn(check, verification["checks"])
        if "advice" in expected:
            advice = card["mode_advice"]
            self.assertEqual(advice and advice["mode"], expected["advice"])
            if advice:
                self.assertFalse(advice["activated"])
                self.assertTrue(advice["requires_opt_in"])
        if not event:
            return
        if event["type"] == "replay":
            self.check_replay(event, card, session, models, config)
            return
        if os.name != "posix":
            self.skipTest("private ledger events require POSIX")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve() / "state"
            self.check_ledger(event, root, card, session, models, config)

    def check_replay(self, event, card, session, models, config):
        if event.get("mutation") == "path":
            card["assignments"][0]["paths"] = ["different/target.txt"]
        session.update(event.get("session", {}))
        if "add_model" in event:
            models[event["add_model"]] = ["high"]
        now = card["created_at"] + event.get("age", 1)
        if event.get("valid"):
            self.assertEqual(revalidate(card, session, models, config, now=now), card)
        else:
            with self.assertRaises(ValueError) as failure:
                revalidate(card, session, models, config, now=now)
            self.assertIn(event["error"], str(failure.exception))

    def check_ledger(self, event, root, card, session, models, config):
        task = session["task"]

        def reserve(who, request):
            return admit(root, task, card, who, request, session, models, config)

        if event["type"] == "admission":
            if "preflight" in event:
                self.assertTrue(reserve("owner", event["preflight"])["allowed"])
            request = dict(event["request"])
            who = event["target"]
            if who != "owner":
                request["launch_id"] = "trial"
            if "error" in event:
                with self.assertRaises(ValueError) as failure:
                    reserve(who, request)
                self.assertIn(event["error"], str(failure.exception))
                return
            result = reserve(who, request)
            if event.get("allow"):
                self.assertTrue(result["allowed"])
                self.assertEqual(result["status"], "reserved_for_dispatch")
                self.assertFalse(result["runtime_observed"])
            else:
                self.assertFalse(result["allowed"])
                self.assertIn(event["deny"], result["stop_reasons"])
                self.assertNotIn("spawn_settings", result)
            return

        if event["type"] == "outcome":
            for i, status in enumerate(event["statuses"]):
                launch_id = f"attempt-{i}"
                who = "part1" if event.get("retry") else f"part{i+1}"
                launch = reserve(who, dict(event.get("budget", {}), launch_id=launch_id))
                self.assertTrue(launch["allowed"])
                if status != "reserved":
                    data = dict(launch_id=launch_id, status=status)
                    for key in ("usage", "observed"):
                        if key in event:
                            data[key] = event[key]
                    operate(root, task, "reconcile" if status == "running" else "settle", data)
            evaluated = outcome(root, task, card, dict(PROOF, **event.get("proof", {})))
            self.assertEqual(evaluated["outcome"], event["expected"])
            self.assertEqual(evaluated["calls"], event.get("calls", len(event["statuses"])))
            return

        if event["type"] == "review":
            proof = self.review_proof(event, root, card, session, models, config)
            self.assertEqual(outcome(root, task, card, proof)["outcome"], event["expected"])
            return

        self.assertEqual(event["type"], "isolation")
        boundary = event["boundary"]
        other_task = task if boundary == "state_root" else task + "-other"
        other_root = root.with_name("other") if boundary == "state_root" else root
        other_session = dict(session, task=other_task)
        other_card = plan(RouteFacts(**card["facts"]), other_session, models, card["packets"], config,
                          mode=card["operating_mode"])
        if boundary == "foreign_card":
            with self.assertRaisesRegex(ValueError, "matching unmodified"):
                admit(root, other_task, card, "part1", dict(launch_id="test"), other_session, models, config)
            self.assertFalse(root.exists())
        elif boundary == "foreign_review":
            proof = self.review_proof(event, root, card, session, models, config)
            self.assertEqual(outcome(root, task, card, proof)["outcome"], "accepted")
            self.review_proof(dict(skip_review=True), other_root, other_card, other_session, models, config)
            self.assertEqual(outcome(other_root, other_task, other_card, proof)["outcome"], "awaiting_review")
        else:
            self.assertIn(boundary, ("state_root", "task"))
            request = dict(launch_id="shared", limits={"max_calls": 1})
            self.assertTrue(reserve("part1", request)["allowed"])
            operate(root, task, "settle", dict(launch_id="shared", status="completed"))
            launch = admit(other_root, other_task, other_card, "part1", request, other_session, models, config)
            self.assertTrue(launch["allowed"])
            for state, name, status in ((root, task, "completed"), (other_root, other_task, "reserved")):
                snapshot = operate(state, name, "status", {})
                self.assertEqual(snapshot["calls"], 1)
                self.assertEqual(snapshot["launches"][0]["status"], status)

    def review_proof(self, event, root, card, session, models, config):
        task = session["task"]
        slot = dict(holds={"review": {"calls": 1}})
        self.assertTrue(admit(root, task, card, "owner", slot, session, models, config)["allowed"])
        proof = dict(PROOF)
        if not event.get("skip_review"):
            request = dict(launch_id="fresh", verification_complete=True, diff_id=DIFF)
            launch = admit(root, task, card, "review", request, session, models, config)
            self.assertTrue(launch["allowed"])
            operate(root, task, "settle", dict(launch_id="fresh", status="completed"))
            proof["review"] = dict(launch_id="fresh", verdict=event.get("verdict", "pass"),
                                   independent=event.get("independent", True), diff_id=DIFF)
        if event.get("different_diff"):
            proof["diff_id"] = "b" * 64
        return proof


def case_test(case):
    def test(self):
        self.check_case(case)
    test.__doc__ = case["objective"]
    return test


for _case in CORPUS["cases"]:
    setattr(RoutingScenarioTests, "test_" + _case["id"], case_test(_case))


if __name__ == "__main__":
    unittest.main()
