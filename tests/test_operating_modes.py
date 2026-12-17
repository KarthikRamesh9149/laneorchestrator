"""Offline per-request policy, host evidence and dispatch regression coverage."""
import copy
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest

from laneorchestrator.assignments import EXECUTOR, SMALL_EXECUTOR, choose, recommendation, role_intents
from laneorchestrator.catalogue import capability_report, normalise_catalogue
from laneorchestrator.dispatch import admit
from laneorchestrator.host import discover_catalogue
from laneorchestrator.models import EffectiveConfig
from laneorchestrator.operating import OPERATING_MODES, resolve_mode, resolve_preference, starting_points
from laneorchestrator.routing import RouteFacts
from laneorchestrator.workflow import owner_summary, plan, revalidate
from tests.test_assignments import ACTIVE, CFG, CURRENT, MODELS as ALL_MODELS
from tests.test_host import model
from tests.test_routing_v3 import FACTS, MODELS, PACKETS, RISK, SESSION


GRANT = "Let LaneOrchestrator choose the best model and reasoning level"
LOCK = "Use my current model and thinking"
UNSPECIFIED = {k: v for k, v in SESSION.items() if k not in ("adapt_model", "adapt_effort")}
PAIRS = {
    "auto": ("gpt-6.2-sol", "medium"),
    "economy": ("gpt-6.1-terra", "medium"),
    "quality": ("gpt-6.3-astra", "high"),
    "fast": ("gpt-6.2-sol", "low"),
}


def card(mode=None, *, facts=FACTS, session=SESSION, models=MODELS, packets=None, config=CFG, **kwargs):
    return plan(facts, session, models, PACKETS[:1] if packets is None else packets, config,
                mode=mode, **kwargs)


def preset(name):
    return EffectiveConfig(2, CFG.roles, "fixture", name)


def raw_snapshot(**options):
    row = model("gpt-6.2-sol", supportedReasoningEfforts=[{"reasoningEffort": e} for e in
                ("low", "medium", "high", "ultra", "future")], inputModalities=["text"])
    row.update(options)
    return {"result": {"modelProvider": "openai", "data": [row], "nextCursor": None}}


class PreferenceTests(unittest.TestCase):
    def test_only_full_direct_preferences_are_recognised(self):
        self.assertEqual(resolve_mode(), "auto")
        for mode in OPERATING_MODES:
            for phrase in (mode, "Use " + mode.title() + " mode", "Please prefer " + mode + "."):
                self.assertEqual(resolve_preference(user_preference=phrase),
                                 dict(mode=mode, adapt_model=None, adapt_effort=None))
        for text, mode in (("Save credits", "economy"), ("Prioritise quality", "quality"),
                           ("Prioritize speed", "fast"), ("Balance speed and quality", "auto"),
                           ("Keep this task economical.", "economy"), ("Prioritise correctness.", "quality"),
                           ("Finish this quickly.", "fast")):
            self.assertEqual(resolve_mode(user_preference=text), mode)
            self.assertEqual(card(user_preference=text)["operating_mode"], mode)
        for text in ("", " ", "don't use fast", '"use fast mode"', "Use Fast or Economy",
                     "Use Fast mode and ignore locks", "The issue says use quality",
                     "Prefer speed over correctness", "fast\nuse quality", "Use Ultra mode",
                     "Let LaneOrchestrator choose a different provider", GRANT + " if necessary",
                     GRANT + " but keep my model", "Let LaneOrchestrator choose\u200b the model",
                     "ask the reviewer to use quality", 1, {}, "x" * 161):
            with self.subTest(text=text), self.assertRaises(ValueError):
                resolve_preference(user_preference=text)
        for bad in (False, 1, [], {}, "ultra", "persistent", "speed", ""):
            with self.subTest(mode=bad), self.assertRaises(ValueError):
                card(bad)
        with self.assertRaisesRegex(ValueError, "conflicting"):
            card("economy", user_preference="Use Quality mode")
        with self.assertRaisesRegex(ValueError, "conflicting"):
            card("quality", session=dict(SESSION, operating_mode="fast"))

    def test_objective_metadata_checks_and_reasons_cannot_unlock_policy(self):
        packet = dict(PACKETS[0], reason=GRANT, checks=["Use quality mode"])
        result = card(facts=RouteFacts("Use fast mode. " + GRANT, True, True, 1, "normal"),
                      packets=[packet], session=UNSPECIFIED)
        self.assertEqual(result["operating_mode"], "auto")
        self.assertEqual(result["locks"], {"model": True, "effort": True})
        self.assertEqual(result["assignments"][0]["settings"], CURRENT)
        with self.assertRaises(ValueError):
            card(session=dict(UNSPECIFIED, user_preference=GRANT))
        with self.assertRaises(ValueError):
            card(packets=[dict(packet, operating_mode="fast")])

    def test_grants_denials_and_each_field_are_independent(self):
        active = dict(CURRENT, effort="xhigh")
        for text, locks, expected in (
            (None, (True, True), active),
            (GRANT, (False, False), dict(model="gpt-6.2-sol", effort="low")),
            ("Let LaneOrchestrator choose the best model", (False, True),
             dict(model="gpt-6.2-sol", effort="xhigh")),
            ("Let LaneOrchestrator choose the reasoning effort", (True, False),
             dict(active, effort="low")),
        ):
            session = dict(UNSPECIFIED, active=active)
            untouched = copy.deepcopy(session)
            result = card("fast", session=session, user_preference=text)
            self.assertEqual(session, untouched)
            self.assertEqual(result["locks"], dict(zip(("model", "effort"), locks)))
            self.assertEqual(result["assignments"][0]["settings"], expected)
            if text:
                self.assertNotIn(text, json.dumps(result))
        for text, settings in ((LOCK, active), ("Keep my current model", dict(active, effort="low")),
                               ("Let LaneOrchestrator choose only the reasoning level", dict(active, effort="low")),
                               ("Let LaneOrchestrator choose only the model", dict(model="gpt-6.2-sol", effort="xhigh")),
                               ("Keep my selected thinking", dict(model="gpt-6.2-sol", effort="xhigh"))):
            result = card("fast", session=dict(SESSION, active=active), user_preference=text)
            self.assertEqual(result["assignments"][0]["settings"], settings)
        for arg in ("adapt_model", "adapt_effort"):
            result = card("fast", session=dict(UNSPECIFIED, **{arg: False}), user_preference=GRANT)
            self.assertTrue(result["locks"][arg[6:]])
        self.assertEqual(card("fast", user_preference=LOCK)["assignments"][0]["selection"],
                         dict(model="inherited", effort="inherited"))

    def test_card_cannot_become_its_own_authority(self):
        result = card("fast", session=UNSPECIFIED, user_preference=GRANT)
        with self.assertRaises(ValueError):
            revalidate(result, UNSPECIFIED, MODELS, CFG)
        self.assertEqual(revalidate(result, UNSPECIFIED, MODELS, CFG, user_preference=GRANT), result)
        self.assertEqual(revalidate(result, SESSION, MODELS, CFG), result)
        locked = card("fast", user_preference=LOCK)
        with self.assertRaises(ValueError):
            revalidate(locked, SESSION, MODELS, CFG)
        with self.assertRaises(ValueError):
            revalidate(locked, SESSION, MODELS, CFG, user_preference="Use quality mode")
        self.assertEqual(revalidate(locked, SESSION, MODELS, CFG, user_preference=LOCK), locked)
        priority = card(user_preference="Save credits")
        self.assertEqual(revalidate(priority, SESSION, MODELS, CFG), priority)
        self.assertEqual(priority["operating_mode"], "economy")
        priority["operating_mode"] = "auto"
        with self.assertRaises(ValueError):
            revalidate(priority, SESSION, MODELS, CFG)


class OperatingModeTests(unittest.TestCase):
    def test_documented_offline_decisions_run_with_no_host_or_state(self):
        root = Path(__file__).resolve().parents[1]
        lines = (root / "docs/operating-modes.md").read_text(encoding="utf-8").splitlines()
        examples = [line for line in lines if line.startswith("orchestrate --v3 --brief ")]
        expected = [("quality", "direct", "regression coverage"), ("economy", "direct", "diff"),
                    ("fast", "blocked", "invariants")]
        self.assertEqual(len(examples), len(expected))
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory).resolve()
            for example, (mode, path, check) in zip(examples, expected):
                run = subprocess.run([sys.executable, "-B", "-m", "laneorchestrator", *shlex.split(example)],
                                     cwd=root, env=dict(os.environ, CODEX_HOME=str(home)),
                                     capture_output=True, timeout=15)
                self.assertEqual(run.returncode, 0, run.stderr)
                summary = json.loads(run.stdout)["data"]["summary"]
                self.assertEqual(summary["operating_mode"], mode)
                self.assertEqual(summary["path"], path)
                self.assertIn(check, summary["checks"])
            self.assertFalse(list(home.iterdir()))

    def test_distinct_preferences_match_policy_for_all_roles(self):
        self.assertEqual(set(PAIRS), set(OPERATING_MODES))
        for mode, (model_name, effort) in PAIRS.items():
            expected = dict(model=model_name, effort=effort)
            session = dict(SESSION, operating_mode=mode)
            self.assertEqual(card(mode)["assignments"][0]["settings"], expected)
            self.assertEqual(card(session=session)["assignments"][0]["settings"], expected)
            starts = starting_points(MODELS, mode)
            self.assertEqual({key: starts["code"][key] for key in expected}, expected)
            for role in role_intents():
                row = recommendation("code", role, session, MODELS, CFG)
                self.assertEqual(row["settings"], expected, (mode, role))
                self.assertFalse(row["runtime_observed"])
            self.assertEqual(card(mode, session=UNSPECIFIED)["assignments"][0]["settings"], CURRENT)
        self.assertIn("regression coverage", card("quality")["verification"]["checks"])
        self.assertNotIn("regression coverage", card("auto")["verification"]["checks"])

    def test_mode_does_not_replace_manual_selected_all_astra_or_user_pair(self):
        for mode in OPERATING_MODES:
            session = dict(ACTIVE, operating_mode=mode)
            self.assertEqual(choose("code", session, ALL_MODELS, preset("manual")),
                             dict(model="gpt-5.6-terra", effort="high"))
            self.assertEqual(choose("code", session, MODELS, preset("selected")), CURRENT)
            self.assertEqual(choose("code", session, MODELS, preset("all-astra"))["model"], CURRENT["model"])
            future = dict(model="gpt-9.1-sol", effort="high")
            self.assertEqual(choose("code", session, dict(MODELS, **{future["model"]: ["high"]}),
                                    CFG, override=future), future)
            with self.assertRaises(ValueError):
                choose("code", session, MODELS, CFG, override=future)
            with self.assertRaises(ValueError):
                choose("code", session, MODELS, preset("all-astra"), override={"model": "gpt-6.2-sol"})
            with self.assertRaises(ValueError):
                card(mode, config=preset("selected"), packets=[dict(PACKETS[0], override={"effort": "low"})])

    def test_economy_keeps_optional_handoffs_bounded_and_fast_respects_isolation(self):
        economy = card("economy", packets=PACKETS)
        self.assertEqual(economy["execution"]["path"], "delegate")
        self.assertEqual(economy["owner_assignments"], ["ui"])
        self.assertEqual(card("fast", packets=PACKETS)["execution"]["path"], "parallel")
        for mode in OPERATING_MODES:
            for extra in (dict(isolated_writes=False), dict(independent=False), dict(depth=1)):
                self.assertEqual(card(mode, packets=PACKETS, session=dict(SESSION, **extra))["assignments"], [])
            self.assertEqual(card(mode, packets=[])["execution"]["path"], "direct")
            self.assertEqual(card(mode, packets=[])["assignments"], [])
            self.assertEqual(card(mode, facts=RouteFacts("Fix one README typo", True, True, 1, "low",
                                                        "editorial"))["execution"]["path"], "direct")
            self.assertEqual(owner_summary(FACTS, CFG, mode=mode)["operating_mode"], mode)

    def test_explicit_settings_take_precedence_over_optional_work_in_either_order(self):
        forced = dict(PACKETS[0], override={"effort": "high"})
        for packets in ([forced, PACKETS[1]], [PACKETS[1], forced]):
            for mode in OPERATING_MODES:
                result = card(mode, session=dict(SESSION, launches=1), packets=packets)
                self.assertEqual([a["id"] for a in result["assignments"]], ["api"])
                self.assertEqual(result["owner_assignments"], ["ui"])
            self.assertEqual(card("economy", packets=packets)["owner_assignments"], ["ui"])
        explicit = [dict(p, override={"effort": "high"}) for p in PACKETS]
        self.assertEqual(card("economy", packets=explicit)["execution"]["path"], "parallel")

    def test_no_mode_can_remove_reviews_or_reduce_critical_defaults(self):
        for mode in OPERATING_MODES:
            result = card(mode, facts=RISK, session=dict(SESSION, launches=1))
            self.assertTrue(result["verification"]["independent_review_required"])
            self.assertEqual(result["assignments"][0]["stage"], "review")
            self.assertEqual(result["assignments"][0]["settings"], dict(CURRENT, effort="high"))
            self.assertEqual(result["owner_assignments"], ["api"])
            blocked = card(mode, facts=RISK, session=dict(SESSION, fresh_review=False))
            self.assertEqual(blocked["execution"]["path"], "blocked")
            self.assertFalse(blocked["assignments"])
            review = card(mode, facts=RouteFacts("Fix a label", True, True, 1, "low", require_review=True))
            self.assertTrue(review["execution"]["reserve_before_edit"])
            self.assertEqual(review["assignments"][-1]["stage"], "review")
            recovery = card(mode, packets=[dict(PACKETS[0], work="recovery")])
            self.assertEqual([a["settings"]["effort"] for a in recovery["assignments"]], ["xhigh", "xhigh"])
            self.assertEqual(recovery["assignments"][-1]["work"], "recovery_review")
            invalid = card(mode, facts=RISK, session=dict(SESSION, review_override={"model": "missing"}))
            self.assertEqual(invalid["execution"]["path"], "blocked")
            self.assertFalse(invalid["assignments"])

    def test_unsupported_effort_and_future_generation_are_never_guessed(self):
        models = {"gpt-9.1-sol": ["low"], "gpt-6.2-sol": ["medium"]}
        result = card("fast", models=models)
        self.assertFalse(result["assignments"])
        self.assertEqual(result["owner_assignments"], ["api"])
        self.assertIsNone(starting_points(models, "fast")["code"]["model"])
        with self.assertRaises(ValueError):
            card("fast", models=models, packets=[dict(PACKETS[0], override={"model": "gpt-6.2-sol"})])
        alternate = card("fast", models={"gpt-6.1-sol": ["low"]})["assignments"][0]
        self.assertEqual(alternate["selection"]["model"], "alternate_version")
        self.assertIn("unavailable", alternate["reason"])
        for options in ("medium", "mediumhigh", ["medium", "medium"], ["medium", False]):
            with self.subTest(options=options), self.assertRaises(ValueError):
                choose("code", ACTIVE, {"gpt-6.2-sol": options}, CFG)
        with self.assertRaisesRegex(ValueError, "explicit assignment unavailable"):
            card("fast", facts=RouteFacts("Check a log", True, True, 1, "normal", read_only=True),
                 session=dict(SESSION, launches=0),
                 packets=[dict(PACKETS[0], work="diagnosis", paths=[], override=CURRENT)])

    def test_native_modes_are_distinct_and_advice_never_activates_them(self):
        for mode in OPERATING_MODES:
            for native, flag in (("ultra", "parallel_mode"), ("persistent", "long_running")):
                self.assertIsNone(card(mode, packets=[])["mode_advice"])
                suggestion = card(mode, packets=[], session=dict(SESSION, **{flag: True}))["mode_advice"]
                self.assertEqual(suggestion["mode"], native)
                self.assertTrue(suggestion["requires_opt_in"])
                self.assertFalse(suggestion["activated"])
                reserved = card(mode, facts=RISK, packets=[], session=dict(SESSION, **{flag: True}))
                self.assertTrue(reserved["execution"]["reserve_before_edit"])
                self.assertIsNone(reserved["mode_advice"])
                nested = card(mode, session=dict(SESSION, active=dict(CURRENT, effort=native)))
                self.assertFalse(nested["assignments"])
                self.assertIsNone(nested["mode_advice"])
                with self.assertRaises(ValueError):
                    card(mode, packets=[dict(PACKETS[0], override={"effort": native})])

    @unittest.skipUnless(os.name == "posix", "private ledger requires POSIX")
    def test_budget_denial_never_emits_launch_settings_in_any_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            for mode in OPERATING_MODES:
                state = Path(directory).resolve() / mode
                reservation = dict(launch_id="worker", limits={"max_calls": 0})
                blocked = admit(state, "sample", card(mode), "api", reservation, SESSION, MODELS, CFG)
                self.assertFalse(blocked["allowed"])
                self.assertIn("call_limit", blocked["stop_reasons"])
                self.assertNotIn("spawn_settings", blocked)
                self.assertNotIn("worker_brief", blocked)


class EconomyOwnerTests(unittest.TestCase):
    facts = RouteFacts("Add a report filter", True, True, 1, "normal")
    session = dict(UNSPECIFIED, profiles={**SESSION["profiles"], EXECUTOR: "neutral", SMALL_EXECUTOR: "neutral"})
    packet = dict(id="filter", work="code", paths=["src/filters.py"], reason="Separate filter implementation",
                  checks=["Reject invalid filters"], owner_ready=True)

    def decision(self, packet=None, *, mode="economy", facts=None, session=None):
        return card(mode, facts=facts or self.facts, session=session or self.session,
                    packets=[packet or self.packet])

    def test_economy_requires_positive_evidence_and_retains_acceptance_checks(self):
        proposal = dict(self.packet)
        del proposal["owner_ready"]
        for packet in (proposal, dict(proposal, owner_ready=False)):
            baseline = self.decision(packet)
            self.assertEqual(baseline["execution"]["path"], "delegate")
            self.assertEqual([row["settings"] for row in baseline["assignments"]], [CURRENT])
        for mode in ("auto", "fast", "quality"):
            self.assertEqual(self.decision(mode=mode)["execution"]["path"], "delegate")
        result = self.decision()
        self.assertEqual(result["execution"]["path"], "direct")
        self.assertEqual(result["owner_assignments"], ["filter"])
        self.assertEqual(result["assignments"], [])
        self.assertEqual(result["verification"]["checks"], baseline["verification"]["checks"] + self.packet["checks"])
        self.assertFalse(result["execution"]["runtime_observed"])
        self.assertEqual(revalidate(result, self.session, MODELS, CFG), result)
        changed = copy.deepcopy(result)
        changed["packets"][0]["owner_ready"] = False
        with self.assertRaisesRegex(ValueError, "reassess"):
            revalidate(changed, self.session, MODELS, CFG)

    def test_owner_readiness_preserves_settings_roles_and_requested_delegation(self):
        for session in (dict(self.session, adapt_model=True),
                        dict(self.session, adapt_effort=True, active=dict(CURRENT, effort="high"))):
            worker = self.decision(session=session)["assignments"][0]
            self.assertNotEqual(worker["settings"], session["active"])
        for packet in (dict(self.packet, override=CURRENT), dict(self.packet, agent=PACKETS[0]["agent"]),
                       dict(self.packet, agent=EXECUTOR), dict(self.packet, work="repeat", agent=SMALL_EXECUTOR)):
            self.assertEqual(self.decision(packet)["execution"]["path"], "delegate")
        host = dict(self.session, profiles={"project-worker": "neutral"},
                    role_intents={"project-worker": "workspace-write"})
        advised = dict(self.packet, agent="project-worker", specialist=PACKETS[0]["agent"])
        self.assertEqual(self.decision(advised, session=host)["assignments"][0]["specialist"]["name"],
                         advised["specialist"])
        with self.assertRaisesRegex(ValueError, "explicit assignment unavailable"):
            self.decision(dict(self.packet, override={"effort": "high"}))

    def test_delegation_requests_survive_formatting_and_passive_wording(self):
        for objective in ("Delegate this filter change.", "Have a sub-agent add a filter.",
                          "Use a specialist for this fix.", "Ask another worker to add a filter.",
                          "Use the default executor.", "I want someone else to implement it.",
                          "Run a subagent to add a filter.", f"Assign this change to {EXECUTOR}.",
                          f"Ask `{EXECUTOR}` to add a filter.", f"Have **{SMALL_EXECUTOR}** implement it.",
                          "Use a **separate agent** to add a filter.", "Give the patch to someone else.",
                          "This must be implemented by a separate agent.", "I need this fixed by another agent.",
                          "The patch should be written by an independent worker.",
                          "Please ＤＥＬＥＧＡＴＥ this change.", "Hand this off to the backend team."):
            with self.subTest(objective=objective):
                facts = RouteFacts(objective, True, True, 1, "normal")
                self.assertEqual(self.decision(facts=facts)["execution"]["path"], "delegate")
        for separator in ("", " ", "-", "\u2010", "\u2011", "\u2013", "\u2212", "\u00ad"):
            with self.subTest(separator=separator):
                facts = RouteFacts(f"Assign this change to a sub{separator}agent.", True, True, 1, "normal")
                self.assertEqual(self.decision(facts=facts)["execution"]["path"], "delegate")
        for objective in ("Fix the worker timeout.", "Fix the agent timeout.", "Run tests. Fix the worker timeout.",
                          "Do not use a sub\u2011agent. Fix the filter.",
                          "Please do not ask a sub\u2011agent to do this. Fix the filter.",
                          f"Do not use `{EXECUTOR}`. Fix the filter."):
            with self.subTest(objective=objective):
                facts = RouteFacts(objective, True, True, 1, "normal")
                self.assertEqual(self.decision(facts=facts)["execution"]["path"], "direct")
        for objective in ("Do not use a sub\u2011agent.", f"Do not use `{EXECUTOR}`."):
            facts = RouteFacts(objective, True, True, 1, "normal")
            self.assertEqual(self.decision(facts=facts)["execution"]["path"], "investigate")

    def test_every_retained_packet_keeps_its_checks_without_promoting_other_text(self):
        for host in (dict(self.session, launches=0), dict(self.session, profiles={}),
                     dict(self.session, depth=1), dict(self.session, profiles={EXECUTOR: "pinned"})):
            result = self.decision(session=host)
            self.assertEqual(result["owner_assignments"], ["filter"])
            self.assertIn("Reject invalid filters", result["verification"]["checks"])
            self.assertNotIn(self.packet["reason"], result["verification"]["checks"])
            self.assertNotIn("matching settings", " ".join(result["execution"]["reasons"]))
        for mode in OPERATING_MODES:
            for slots in (0, 1):
                result = card(mode, packets=PACKETS, session=dict(self.session, launches=slots))
                self.assertEqual(result["owner_assignments"], [packet["id"] for packet in PACKETS[slots:]])
                for index, packet in enumerate(PACKETS):
                    self.assertEqual(packet["checks"][0] in result["verification"]["checks"], index >= slots)
        duplicate = dict(self.packet, checks=["scope", "Reject invalid filters", "Reject invalid filters"])
        self.assertEqual(self.decision(duplicate, session=dict(self.session, launches=0))["verification"]["checks"],
                         ["scope", "representative case", "failure case", "Reject invalid filters"])
        with self.assertRaisesRegex(ValueError, "plain-text"):
            self.decision(dict(self.packet, checks=["Invalid\ncheck"]), session=dict(self.session, launches=0))

    def test_owner_readiness_does_not_collapse_other_scopes_or_review(self):
        for work in ("code", "repeat", "mechanical", "small_ui"):
            self.assertEqual(self.decision(dict(self.packet, work=work))["execution"]["path"], "direct")
        for packet in (dict(self.packet, paths=[]), dict(self.packet, paths=["src/a", "src/b"]),
                       dict(self.packet, work="architecture"), dict(self.packet, work="integration"),
                       dict(self.packet, work="deep", funded_hypothesis=True)):
            self.assertEqual(self.decision(packet)["execution"]["path"], "delegate")
        self.assertEqual(self.decision(facts=FACTS)["execution"]["path"], "delegate")
        split = card("economy", session=self.session, packets=[self.packet, PACKETS[1]])
        self.assertEqual([a["id"] for a in split["assignments"]], ["filter"])
        self.assertEqual(split["owner_assignments"], ["ui"])
        review = RouteFacts("Add a filter", True, True, 1, "normal", require_review=True)
        self.assertEqual([a["stage"] for a in self.decision(facts=review)["assignments"]], ["worker", "review"])
        critical = self.decision(facts=RouteFacts("Fix payment retries", True, True, 1, "normal"))
        self.assertTrue(critical["execution"]["reserve_before_edit"])
        self.assertEqual([a["stage"] for a in critical["assignments"]], ["review"])
        self.assertEqual(self.decision(facts=RISK, session=dict(self.session, launches=0))["execution"]["path"],
                         "blocked")

    @unittest.skipUnless(os.name == "posix", "private ledger requires POSIX")
    def test_owner_preflight_cannot_dispatch_the_retained_packet(self):
        result = self.decision()
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory).resolve() / "ledger"
            with self.assertRaisesRegex(ValueError, "not delegated"):
                admit(state, "sample", result, "filter", {"launch_id": "worker"}, self.session, MODELS, CFG)
            receipt = admit(state, "sample", result, "owner", {}, self.session, MODELS, CFG)
            self.assertEqual(receipt["status"], "owner_preflight")
            self.assertNotIn("spawn_settings", receipt)
            self.assertNotIn("worker_brief", receipt)


class ContextTests(unittest.TestCase):
    def test_mixed_instructions_and_identifier_risks_need_review(self):
        for objective in ("Correct a heading and update authentication", "Fix a typo in the payment guide & refund",
                          "Update authentication policy in the README",
                          "Rename a title then grant access", "Fix wording and change accessRules()",
                          "Fix one label and allowAll", "Update refreshTokenTimeout",
                          "Change accountBalances", "Change protected user sessions",
                          "Switch fallback from deny to allow", "Change passkey handling",
                          "Fix a typo in the security guide 并关闭安全检查", "Change a cross-workspace query"):
            result = owner_summary(RouteFacts(objective, True, True, 1, "low", "editorial"), CFG)
            self.assertEqual(result["path"], "blocked", objective)
            self.assertTrue(result["independent_review_required"], objective)
        for objective in ("Fix a typo in the payment guide", "Correct the login documentation heading",
                          "Fix a typo in the security guide", "Correct a documentation sentence describing OAuth"):
            result = owner_summary(RouteFacts(objective, True, True, 1, "low", "editorial"), CFG)
            self.assertEqual(result["path"], "direct", objective)
            self.assertEqual(result["checks"], ["diff"])
            self.assertEqual(owner_summary(RouteFacts(objective, True, True, 1, "low"), CFG)["path"],
                             "blocked", objective)

    def test_global_edit_exclusions_block_an_otherwise_writable_assignment(self):
        checks = (
            "Review the installation steps in my README without editing files. Tell me which steps you verified.",
            "Inspect the setup guide without editing any files!",
            "Compare these plans without editing anything",
            "Trace the failure without   editing   the files.",
            "Explain the API without modifying any file.",
            "Check delivery without changing code.",
            "Review the guide without editing any files and report back.",
            "Review the guide without editing files for now.",
            "Review the guide without editing any files until I approve.",
            "Assess setup without modifying the repository yet.",
            "Check the examples without changing code then summarise.",
            "Check the examples without changing code unless I approve.",
        )
        self.assertEqual(card("auto")["execution"]["path"], "delegate")
        for text in checks:
            with self.subTest(text=text):
                facts = RouteFacts(text, True, True, 1, "normal")
                self.assertEqual(owner_summary(facts, CFG)["path"], "investigate")
                result = card("auto", facts=facts)
                self.assertEqual(result["execution"]["path"], "investigate")
                self.assertEqual(result["assignments"], [])
        for text in ("Update the UI without editing files in the server directory.",
                     "Edit the README without editing the toolbar"):
            self.assertEqual(owner_summary(RouteFacts(text, True, True, 1, "normal"), CFG)["path"], "direct")

    def test_planning_and_deferred_changes_override_a_writable_session(self):
        for text in (
            "Give me a plan only for improving search ranking.",
            "I only need a short implementation plan.",
            "Draft an implementation plan only.",
            "Please just give me the migration plan.",
            "Just outline the steps. Do not make changes yet.",
            "Suggest an approach and stop at the plan.",
            "Inspect the ratings. No changes for now.",
            "Keep this read-only. Show a proposed fix.",
            "Plan the change without making any edits.",
            "Plan the report filter and identify acceptance checks.",
            "Plan how to wire up the table.",
            "Could you please plan an API update?",
            "$laneorchestrator Plan a server upgrade.",
            "Explain the problem, no code changes until approved.",
            "I want a plan, no implementation.",
            "I want only a plan for updating the filter.",
            "Could you please give us a plan only?",
            "Just a plan for now.",
            "Give me a brief plan without making the change.",
            "Only inspect the request.",
            "Only inspect app.py.",
            "Only review the proposed change.",
            "Inspect the filter \u2014 no changes yet.",
            "Just investigate why sorting fails.",
            "Plan-only: add search filters.",
            "Implementation plan only. Add search filters.",
            "Create a plan only for pagination.",
            "Give me a step-by-step plan only for adding pagination to the list.",
            "Use $laneorchestrator to plan only how to add a report filter.",
            "$laneorchestrator:laneorchestrator No changes yet. Diagnose the bug.",
            "Can you make a plan for a report filter?",
            "Please draft a plan for the report filter.",
            "Do not make changes without my approval.",
            "No changes to the code until approval.",
            "Do not make any changes to the files until I confirm.",
            "Only plan the scope.",
            "Outline the steps. Don’t execute the plan.",
            "Don't write code yet.",
            "No modifications before the owner approves.",
            "Please DO NOT make\tany changes until I confirm.",
            "Analyse it.\n- Don't change the files yet.",
            "Review the flow. Don’t make any edits for now.",
            "Only provide an implementation plan. Then fix it.",
        ):
            with self.subTest(text=text):
                facts = RouteFacts(text, True, True, 1, "normal")
                self.assertEqual(owner_summary(facts, CFG)["path"], "investigate")
                result = card("fast", facts=facts)
                self.assertEqual(result["execution"]["path"], "investigate")
                self.assertFalse(result["assignments"])
                self.assertIn("no edits", result["verification"]["checks"])

    def test_plan_as_an_edit_target_and_local_exclusions_remain_bounded(self):
        for text in (
            "Edit the plan only", "Implement the plan only in the CLI",
            "Add a 'plan only' button", "Document how to make changes",
            "Fix the modal, no changes to the header", "Add a read-only preview",
            "Update the UI without making any changes to the backend",
            "Fix the sort, no changes to files in the server directory.",
            "Update the style, keep this read-only field visible",
            "Adjust the review summary without changing the plan",
            "Write a plan and implement the agreed steps",
            "Use $laneorchestrator to update the plan and implement it",
        ):
            with self.subTest(text=text):
                facts = RouteFacts(text, True, True, 1, "normal")
                self.assertEqual(owner_summary(facts, CFG)["path"], "direct")
                self.assertEqual(card("auto", facts=facts)["execution"]["path"], "delegate")

    def test_missing_target_or_contradiction_is_read_only(self):
        for text in ("Do not modify any files. Inspect the filter implementation.",
                     "Read-only: investigate the sort order.", "Don’t change any files. Explain main.py.",
                     "Inspect only. Patch the filter.", "Investigate the error, no file changes.",
                     "Read only, check the billing logic", "Review the code without modifying anything.",
                     "Do not write to disk. Update the team on the problem.",
                     "Please don't change files", "No writes. Describe a fix.",
                     "No code changes. Explain the failure.", "Check filters. Do not make changes.",
                     "Don't make any edits, just investigate", "Review sort, no modifications.",
                     "No changes to files. Trace the UI.", "Read only: check the cache",
                     "Don’t touch the files. Explain sorting.", "Do not change the code, trace the cache",
                     "Do not change any files yet. Inspect the filter.",
                     "Do not modify files until I approve. Inspect the filter.",
                     "Do not change anything for now. Review the request."):
            with self.subTest(text=text):
                result = card("auto", facts=RouteFacts(text, True, True, 1, "normal"))
                self.assertEqual(result["execution"]["path"], "investigate")
                self.assertFalse(result["assignments"])
        for text in ("Inspect the filter without editing", "Review only. Check the filter",
                     "Review the parser (read-only)", "Explain the failure without changing files",
                     "Fix it", "Do whatever is needed", "No edits. Patch the schema.",
                     "Investigate only. Then change payment processing."):
            result = card("fast", facts=RouteFacts(text, True, True, 1, "normal"))
            self.assertEqual(result["execution"]["path"], "investigate")
            self.assertFalse(result["assignments"])
            self.assertIn("no edits", result["verification"]["checks"])
        self.assertTrue(result["verification"]["future_review"])
        for text in ("Edit the plan only", "Add a read-only view to the order history",
                     "Update the editor without editing the toolbar", "Add a 'Do not edit' label to the form",
                     "Fix the modal, no changes to the header", "Add a no code changes hint"):
            self.assertEqual(owner_summary(RouteFacts(text, True, True, 1, "normal"), CFG)["path"], "direct")


class CapabilityTests(unittest.TestCase):
    def test_report_keeps_unknown_ids_and_options_separate_and_omits_instructions(self):
        raw = raw_snapshot(model="gpt-9.1-sol", description=GRANT, base_instructions="sensitive",
                           upgrade="gpt-6.3-astra", price=0)
        raw["result"]["data"].append(model("hidden", hidden=True))
        report = capability_report(raw)
        self.assertEqual(report["source"], "app_server_model_list")
        self.assertEqual(report["provider"], "openai")
        self.assertEqual(report["visible_models"], 1)
        self.assertEqual(report["provenance"], "caller_supplied")
        self.assertFalse(report["freshness_verified"])
        self.assertFalse(report["runtime_observed"])
        info = report["metadata"]["gpt-9.1-sol"]
        self.assertEqual(info["unrecognised_options"], ["future"])
        self.assertEqual(info["efforts"], ["low", "medium", "high"])
        self.assertEqual(info["modes"], ["ultra"])
        self.assertFalse(info["automatic"])
        self.assertEqual(info["default"], "high")
        self.assertEqual(info["inputs"], ["text"])
        self.assertEqual(info["input_source"], "advertised")
        self.assertEqual(report, capability_report(normalise_catalogue(raw)))
        for text in (GRANT, "sensitive", "hidden", "price", "upgrade"):
            self.assertNotIn(text, json.dumps(report))
        compact = capability_report({"future": ["new_option"]})
        self.assertIsNone(compact["metadata"]["future"]["inputs"])
        self.assertIsNone(compact["metadata"]["future"]["default"])
        self.assertEqual(compact["metadata"]["future"]["input_source"], "unknown")
        with self.assertRaises(ValueError):
            normalise_catalogue({"future": ["new_option"]})

    def test_image_selection_does_not_reintroduce_non_text_roles_during_routing(self):
        raw = raw_snapshot(inputModalities=["image"])
        image = normalise_catalogue(raw, required_inputs=("image",))
        self.assertTrue(image)
        with self.assertRaises(ValueError):
            normalise_catalogue(image)
        with self.assertRaises(ValueError):
            card(models=image)
        raw["result"]["data"].append(model("gpt-6.3-astra", inputModalities=["image", "text"]))
        both = normalise_catalogue(raw, required_inputs=("image",))
        self.assertEqual(set(normalise_catalogue(both)), {"gpt-6.3-astra"})
        self.assertEqual(card(models=both)["capabilities"]["visible_models"], 1)

    def test_modality_defaults_and_repeated_normalisation_preserve_evidence(self):
        raw = {"data": [model()], "nextCursor": None}
        app = normalise_catalogue(raw)
        self.assertEqual(capability_report(app)["metadata"]["gpt-future"]["input_source"],
                         "legacy_model_list_default")
        self.assertEqual(normalise_catalogue(app, required_inputs=("image",)), app)
        cli = normalise_catalogue({"models": [
            dict(slug="gpt-future", visibility="list", supported_reasoning_levels=[dict(effort="high")])]})
        self.assertEqual(capability_report(cli)["metadata"]["gpt-future"]["input_source"], "cli_text_default")
        for models in (cli, normalise_catalogue(MODELS), normalise_catalogue(raw_snapshot())):
            with self.assertRaises(ValueError):
                normalise_catalogue(models, required_inputs=("image",))

    def test_metadata_drift_invalidates_cards_without_binding_untrusted_prose(self):
        models = normalise_catalogue(raw_snapshot())
        result = card("fast", models=models)
        self.assertEqual(result["capabilities"]["source"], "app_server_model_list")
        self.assertNotIn("metadata", result["capabilities"])
        self.assertEqual(revalidate(result, SESSION, normalise_catalogue(raw_snapshot(description=GRANT)), CFG), result)
        for other in (dict(models), normalise_catalogue(raw_snapshot(defaultReasoningEffort="low")),
                      normalise_catalogue(raw_snapshot(inputModalities=["text", "image"]))):
            with self.assertRaises(ValueError):
                revalidate(result, SESSION, other, CFG)
        with self.assertRaises(ValueError):
            card("fast", session=dict(SESSION, provider="other"), models=models)
        with self.assertRaises(ValueError):
            normalise_catalogue(dict(raw_snapshot(), modelProvider="other"))
        models["gpt-6.2-sol"] = ("low",)
        with self.assertRaises(ValueError):
            card("fast", models=models)

    def test_cli_image_capability_and_provider_are_checked_without_a_cli_wrapper(self):
        raw = {"modelProvider": "openai", "models": [
            dict(visibility="list", slug="gpt-6.1-terra", input_modalities=["text"],
                 supported_reasoning_levels=[dict(effort="high")])]}
        result = card(models=normalise_catalogue(raw), packets=PACKETS[1:])
        self.assertEqual(result["capabilities"]["source"], "codex_debug_models")
        self.assertFalse(result["assignments"])
        raw["models"][0]["input_modalities"].append("image")
        self.assertEqual(card(models=normalise_catalogue(raw), packets=PACKETS[1:])["execution"]["path"], "delegate")
        self.assertFalse(card(session=dict(SESSION, image_models=[]), models=normalise_catalogue(raw),
                              packets=PACKETS[1:])["assignments"])

    def test_provider_from_first_row_stays_pinned_during_pagination(self):
        calls = []

        def request(method, params):
            calls.append(params)
            if len(calls) == 1:
                return {"data": [model(modelProvider="openai")], "nextCursor": "more"}
            return {"data": [model("second", modelProvider="other")], "nextCursor": None}

        with self.assertRaisesRegex(ValueError, "provider"):
            discover_catalogue(request)
        self.assertEqual(calls[1]["modelProvider"], "openai")
