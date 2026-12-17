import copy
from dataclasses import replace
import unittest

from laneorchestrator.assignments import EXECUTOR
from laneorchestrator.routing import RouteFacts
from laneorchestrator.workflow import owner_summary, plan, revalidate
from tests.test_assignments import ACTIVE, CFG, CURRENT
from tests.test_catalogue import MODELS

BACK = "laneorchestrator-voltagent-backend-developer"
FRONT = "laneorchestrator-voltagent-frontend-developer"
REVIEW = "laneorchestrator-sol-reviewer"
SESSION = dict(ACTIVE, session_id="s1", task="sample", writable=True, launches=3,
               isolated_writes=True, independent=True, fresh_review=True, image_models=list(MODELS),
               profiles={BACK: "neutral", FRONT: "neutral", REVIEW: "neutral"})
PACKETS = [
    dict(id="api", work="code", agent=BACK, paths=["src/api.py"], reason="Separate API owner",
         checks=["check invalid filters"]),
    dict(id="ui", work="small_ui", agent=FRONT, paths=["src/form.ts"], reason="Independent layout",
         checks=["check clipping"]),
]
FACTS = RouteFacts("Add filters", True, True, 2, "normal")
RISK = RouteFacts("Fix duplicate payments", True, True, 1, "high")


def route(facts=FACTS, packets=None, session=SESSION, models=MODELS):
    return plan(facts, session, models, packets or [], CFG, now=900)


class RouteTests(unittest.TestCase):
    def test_read_only_first_task_reports_its_actual_scope(self):
        review = replace(FACTS, read_only=True, objective=(
            "Review the installation steps in my README without editing files. "
            "Tell me which steps you verified."
        ))
        summary = owner_summary(review, CFG)
        self.assertEqual(summary["path"], "investigate")
        self.assertIn("no edits", summary["checks"])
        self.assertEqual(summary["reasons"], ["Inspect scope without edits"])

    def test_function_contract_after_a_change_request_is_not_a_planning_command(self):
        for text in ("Fix scheduler.plan(day). Plan returns the next available slot.",
                     "Please update plan(items).\nplan yields a sequence of events.",
                     "Update plan(items). Plan returns None if no items match.",
                     "Update plan(items). Plan returns [] for the empty case.",
                     "Change the API and plan.md in the same patch.",
                     "Refactor the queue and plan(job). Plan accepts an optional timeout.",
                     "Implement `plan(rows)`. Plan produces a grouped result."):
            with self.subTest(text=text):
                facts = RouteFacts(text, True, True, 1, "normal")
                self.assertEqual(route(facts)["execution"]["path"], "direct")
                worker = dict(PACKETS[0], paths=["scheduler.py"], reason="Own the scheduling change",
                              checks=["Check the next slot"])
                self.assertEqual(route(facts, [worker])["execution"]["path"], "delegate")

    def test_function_names_never_grant_authority_or_suppress_another_plan_request(self):
        prefix = "Update plan(day). Plan returns the next slot. "
        for text in ("Plan returns for the shop.", "Plan the change to plan(day).",
                     "Refactor scheduler.plan(day). Plan returns and refunds.",
                     "Fix a typo. Plan returns a week in advance.",
                     "Update plan(). Please plan returns for a new shop.",
                     "Update plan(). Plan. Wait for approval.",
                     prefix + "Plan a migration.", prefix + "Just give me a plan.",
                     prefix + "Do not edit.", prefix + "You must not edit yet.",
                     prefix + "You must not make any changes.", prefix + "Can both jobs run in parallel?"):
            with self.subTest(text=text):
                result = route(RouteFacts(text, True, True, 2, "normal"), PACKETS)
                self.assertEqual(result["execution"]["path"], "investigate")
                self.assertFalse(result["assignments"])
        facts = RouteFacts(prefix, True, True, 2, "normal", read_only=True)
        self.assertFalse(route(facts, PACKETS)["assignments"])
        probe = dict(id="read", work="diagnosis", agent=BACK, reason="Inspect", checks=["Inspect"])
        for hold in ("No delegating.", "You must not delegate.", "Do not use any subagents."):
            restricted = RouteFacts(prefix + hold, True, True, 2, "normal", read_only=True)
            self.assertFalse(route(restricted, [probe])["assignments"])
        owner = RouteFacts(prefix + "Do not delegate.", True, True, 2, "normal")
        self.assertEqual(route(owner, PACKETS)["execution"]["path"], "direct")
        high = RouteFacts(prefix, True, True, 2, "high")
        self.assertTrue(route(high, PACKETS)["verification"]["independent_review_required"])
        self.assertEqual(route(high, PACKETS, dict(SESSION, launches=0))["execution"]["path"], "blocked")

    def test_separate_plan_and_approval_holds_survive_an_explicit_edit_request(self):
        probe = dict(id="inspect", work="diagnosis", agent=BACK, reason="Inspect", checks=["Inspect"])
        for prefix in ("Fix the report. ", "Update plan(day). Plan returns the next slot. "):
            for hold in ("Give me a plan before editing.", "Please provide a plan before you edit.",
                         "Create a plan and wait for my approval.", "Draft an implementation plan first.",
                         "Draft a plan before making changes.", "Wait for my approval before editing.",
                         "First give me a plan before editing.", "First plan the change.",
                         "Please first give me a plan.", "Then please wait for my confirmation.",
                         "Before editing, give me a plan.", "Ask for my confirmation before proceeding.",
                         "Hold off on edits until I approve.", "Only edit after my approval.",
                         "Wait for me to approve.", "Pause until we confirm.", "You must not start until I agree.",
                         "Get explicit approval.", "Await my approval.", "First ask me before making changes.",
                         "Wait until I confirm.", "Get my approval first.", "Ask me before editing.",
                         "Then wait for my OK.", "Apply the change only after I approve.",
                         "Wait for explicit user approval.", "Only edit once approved.",
                         "Please do not write any code.", "Don't write any files.",
                         "Do not write to any files.", "Wait until approved.", "Wait for me to sign off.",
                         "Confirm with me before editing.", "Wait for approval before implementing.",
                         "Wait for my sign-off.", "Get my OK before editing.", "Then wait for me.",
                         "Apply the change only after approval.", "Edit only once approved.",
                         "Give me a plan and explain the risks of changing scheduler.plan(day).",
                         "Give me a plan and list the files that would change.",
                         "Draft a plan and identify what needs independent review.",
                         "Show me the plan then describe the implementation.",
                         "Give me a plan and let me approve it before you start.",
                         "Write a plan then implement it only after approval.",
                         "Draft a plan then implement it. Wait for my approval.",
                         "Give me a plan and then discuss the risks.",
                         "Give me a plan with an estimate.", "Give me a plan + risks.",
                         "Give me a plan covering the scope.", "Give me a plan then apply it after I approve.",
                         "Write a plan and implement it when I approve.",
                         "Make a plan then implement it if I approve.",
                         "Give me a plan and implement it once approved.",
                         "Write a plan then implement it only if I approve.",
                         "Fix the bug after I approve.", "Implement the change after my sign-off.",
                         "Create a plan and then apply it when approved.",
                         "Give me a plan and wait.", "Show me a plan then stop.",
                         "Ask me to approve first.", "Do not make changes until I confirm.",
                         "Do not proceed until I approve.", "Wait for sign-off.",
                         "I need a plan.", "Show me the plan first.", "Give me a plan first, then wait."):
                with self.subTest(prefix=prefix, hold=hold):
                    for proposed in ([], PACKETS, [probe]):
                        card = route(RouteFacts(prefix + hold, True, True, 2, "high"), proposed)
                        self.assertEqual(card["execution"]["path"], "investigate")
                        self.assertFalse(card["assignments"])
                        self.assertFalse(card["owner_assignments"])
                        self.assertTrue(card["verification"]["future_review"])
                        self.assertIn("no edits", card["verification"]["checks"])

    def test_approval_conditions_are_holds_regardless_of_action_or_subject(self):
        read = dict(id="probe", work="diagnosis", agent=BACK, reason="Inspect", checks=["Inspect"])
        for action in ("Write a plan and implement it", "Fix the bug", "Update scheduler.plan(day)"):
            for condition in ("after approval", "after sign-off", "after confirmation", "after permission",
                              "after receiving approval", "only after getting my go-ahead",
                              "after obtaining explicit approval", "once approval is granted",
                              "once you have approval", "once I have approved it", "if I approve it",
                              "when my approval comes through", "upon approval", "subject to my approval",
                              "pending team approval", "after the owner approves", "after you get approval",
                              "with my approval", "after I say yes", "when I give you the green light",
                              "once signed off", "upon my consent", "after I review it",
                              "only with prior approval", "after getting the green light", "after I sign off"):
                with self.subTest(action=action, condition=condition):
                    text = f"{action} {condition}."
                    for readonly, proposals in ((False, PACKETS), (True, [read])):
                        facts = RouteFacts(text, True, True, 2, "high", read_only=readonly)
                        card = route(facts, proposals)
                        self.assertEqual(card["execution"]["path"], "investigate")
                        self.assertFalse(card["assignments"])
                        self.assertTrue(card["verification"]["future_review"])
                        self.assertIn("no edits", card["verification"]["checks"])
                    self.assertEqual(owner_summary(RouteFacts(text, True, True, 1, "normal"), CFG)["path"],
                                     "investigate")

    def test_capacity_questions_never_launch_a_worker_to_find_out(self):
        read = dict(id="inspect", work="diagnosis", agent=BACK, reason="Investigate", checks=["Inspect"])
        for objective in (
            "Use $laneorchestrator to check whether two coding tasks can run in parallel within my budget.",
            "$laneorchestrator:laneorchestrator Can these two workers run at the same time?",
            "Could we run both changes concurrently?",
            "Please assess if these jobs fit the remaining budget.",
            "Do we have enough slots for a reviewer?",
            "Is there enough capacity to assign a second worker?",
            "How many launches are left?",
            "Check whether we can run the tests and docs in parallel",
            "Can the API and UI work overlap?",
            "We have two workers. Can we run them in parallel?",
            "Can we afford two more calls?",
            "Check whether we have enough calls left.",
            "How many credits remain?",
            "Given the current workload, is there capacity to add a reviewer?",
            "Please tell me if the jobs can run together.",
            "Is a parallel run possible within the current budget?",
            "Would these tasks fit our token budget? Then implement the change.",
            "Can we safely parallelise these tasks?",
            "Use $laneorchestrator --v3 to check whether two coding tasks can run in parallel within my budget.",
            "Given this budget, can we run both jobs in parallel?",
            "Use $laneorchestrator to check whether two coding tasks can run\nin parallel within my budget.",
            "How many calls do I have left?",
            "How much of my token allowance is available?",
            "Please confirm whether these tasks can run in parallel within my budget.",
            "Do two independent tasks fit our remaining budget?",
            "Are we within budget?",
            "Do not launch any workers. What is our budget?",
            "With 10 calls left, is running in parallel possible?",
            "Could you check how many tokens we have left?",
            "What's my remaining budget?",
            "Ｃａｎ we run both jobs in pa\u200brallel?",
        ):
            with self.subTest(objective=objective):
                facts = RouteFacts(objective, True, True, 2, "normal")
                for proposal in (PACKETS, [read], []):
                    result = route(facts, proposal)
                    self.assertEqual(result["execution"]["path"], "investigate")
                    self.assertFalse(result["assignments"])
                    self.assertFalse(result["owner_assignments"])
                    self.assertIn("no edits", result["verification"]["checks"])
                    self.assertIn("confirm capacity before launch", result["verification"]["checks"])

    def test_capacity_question_keeps_future_review_and_explicit_override_constraints(self):
        facts = RouteFacts("Can two payment migration jobs run in parallel?", True, True, 2, "high")
        answer = route(facts, PACKETS)
        self.assertTrue(answer["verification"]["future_review"])
        self.assertFalse(answer["verification"]["independent_review_required"])
        self.assertFalse(answer["assignments"])
        with self.assertRaisesRegex(ValueError, "explicit assignment unavailable"):
            route(facts, [dict(PACKETS[0], override=SESSION["active"])])

    def test_manifest_planning_requests_do_not_create_implementation_assignments(self):
        from pathlib import Path
        import json
        portable = json.loads((Path(__file__).resolve().parents[1] / "plugin.json").read_text(encoding="utf8"))
        _, migration, parallel = portable["extensions"]["com.openai"]["interface"]["defaultPrompt"]
        for objective, later_review in ((migration, True), (parallel, False)):
            for slots in (0, 1, 2):
                result = route(RouteFacts(objective, True, True, 2, "normal"), PACKETS,
                               session=dict(SESSION, launches=slots))
                self.assertEqual(result["execution"]["path"], "investigate")
                self.assertEqual(result["verification"]["future_review"], later_review)
                self.assertFalse(result["assignments"])
                self.assertFalse(result["owner_assignments"])

    def test_a_plan_is_an_owner_assessment_even_with_a_read_only_packet(self):
        packet = dict(id="inspect", work="diagnosis", agent=BACK, reason="Inspect", checks=["Inspect"])
        for text in ("  Plan a filter change.", "Plan the migration.", "Plan database migration.", "Just give me a plan.",
                     "Use $laneorchestrator to plan a database migration and identify what needs independent review.",
                     "Give me a plan and explain the risks.",
                     "Draft a plan then outline a safe implementation.",
                     "Could you please give me a plan for updating the parser?"):
            with self.subTest(text=text):
                decision = route(RouteFacts(text, True, True, 1, "normal"), [packet])
                self.assertEqual(decision["execution"]["path"], "investigate")
                self.assertFalse(decision["assignments"])
                restricted = route(RouteFacts(text, True, True, 1, "normal", read_only=True), [packet])
                self.assertEqual(restricted["execution"]["path"], "investigate")
                self.assertFalse(restricted["assignments"])
        requested = route(RouteFacts("Diagnose intermittent failures.", True, True, 1, "normal",
                                     read_only=True), [packet])
        self.assertEqual(requested["execution"]["path"], "delegate")
        self.assertFalse(requested["assignments"][0]["write"])

    def test_preserve_requested_read_only_help_unless_launch_is_forbidden(self):
        packet = dict(id="inspect", work="diagnosis", agent=BACK, reason="Inspect", checks=["Inspect"])
        for text in ("Keep this read-only. Use the backend specialist to diagnose intermittent failures.",
                     "Please do not write any code. Use the backend specialist to diagnose the issue.",
                     "Just investigate these failures using the backend specialist.",
                     "Ask the backend specialist to review only."):
            with self.subTest(text=text):
                card = route(RouteFacts(text, True, True, 1, "normal", read_only=True), [packet])
                self.assertEqual(card["execution"]["path"], "delegate")
                self.assertFalse(card["assignments"][0]["write"])
        for text in ("Do not launch any workers. Diagnose this.",
                     "Do not dispatch any workers. Review the code.",
                     "No delegating. Review the code.",
                     "You must not delegate. Inspect the code.",
                     "Do not use other agents. Inspect only.",
                     "Review the API without using a specialist.",
                     "Please don't delegate. Inspect only.",
                     "No subagents. Review the API.",
                     "Investigate without spawning agents.",
                     "Use $laneorchestrator --v3 to plan a schema migration."):
            with self.subTest(text=text):
                for proposed in ([packet], PACKETS, []):
                    card = route(RouteFacts(text, True, True, 2, "normal"), proposed)
                    self.assertEqual(card["execution"]["path"], "investigate")
                    self.assertFalse(card["assignments"])
                    self.assertFalse(card["owner_assignments"])

    def test_worker_prohibition_keeps_explicit_implementation_with_owner_and_preserves_review(self):
        for text in ("Fix a typo in the README without delegating.",
                     "Fix a typo in README. Do not delegate.",
                     "Implement the change without using a worker.",
                     "Update plan(day). Plan returns the next slot. No delegating.",
                     "Update plan(day). Plan returns the next slot. You must not delegate.",
                     "Refactor the filter without launching a new agent.",
                     "No sub-agents. Update both components.",
                     "Please don't use any other agents. Fix the tests.",
                     "Do it yourself. Implement the formatter.",
                     "Implement the formatter without delegation.",
                     "Update the formatter without delegating to anyone."):
            for slots in (0, 3):
                with self.subTest(text=text, slots=slots):
                    session = dict(SESSION, launches=slots)
                    for proposed in (PACKETS, []):
                        result = route(RouteFacts(text, True, True, 2, "normal"), proposed, session)
                        self.assertEqual(result["execution"]["path"], "direct")
                        self.assertFalse(result["assignments"])
                        self.assertEqual(result["owner_assignments"], [p["id"] for p in proposed])
                    critical = route(RouteFacts(text, True, True, 2, "high"), PACKETS, session)
                    self.assertEqual(critical["execution"]["path"], "blocked")
                    self.assertFalse(critical["assignments"])
                    self.assertTrue(critical["verification"]["independent_review_required"])
        for text in ("Do not delegate. Plan a change.", "No agents. Do not edit. Fix the typo.",
                     "Fix the typo without delegating. Check whether both jobs can run in parallel."):
            self.assertEqual(route(RouteFacts(text, True, True, 1, "normal"),
                                   PACKETS)["execution"]["path"], "investigate")

    def test_parallel_implementation_requests_and_local_budget_copy_keep_their_intent(self):
        for text in (
            "Run the two independent fixes in parallel.",
            "Can you run these two fixes in parallel?",
            "Can you implement a worker budget?",
            "Implement a check for whether two tasks can run in parallel.",
            "Show remaining slots in the worker budget panel.",
            "Add a 'Can these jobs overlap?' tooltip.",
            "Implement a count of calls left in the budget panel.",
            "Add a 'Do not launch workers' tooltip.",
            "Add a 'Wait for approval' label.",
            'Add an "Only after approval" tooltip.',
            'Add an "After approval" button.',
            'Add the "Send after approval" button.',
            "Update the approval column after sorting.",
            "Show the banner after approval status changes.",
            'Add an "Only after I approve" checkbox.',
            "Write a plan then implement the agreed steps.",
            "Write a plan and implement the agreed steps.",
            "Create the plan and then apply it.",
            "Write a plan and then fix the bug.",
            "Give me a plan then implement the changes.",
            "Write a plan, then implement the fix.",
            "Create a plan selector and a save button.",
            "Update api.plan(day). Plan returns a list. Separately repair the form layout.",
            "Create a plan.md file with a release checklist.",
            "Implement a plan selector and add an approval column.",
        ):
            with self.subTest(text=text):
                self.assertEqual(route(RouteFacts(text, True, True, 2, "normal"), PACKETS)["execution"]["path"],
                                 "parallel")
        change = route(RouteFacts("Use $laneorchestrator to add a concurrency limit to the batch exporter.",
                                  True, True, 2, "normal"), PACKETS)
        self.assertFalse(change["execution"]["investigation_only"])
        self.assertTrue(change["verification"]["independent_review_required"])
        self.assertTrue(change["execution"]["reserve_before_edit"])

    def test_stream_recovery_requires_fresh_review_even_at_normal_declared_risk(self):
        for text in ("Fix event-stream recovery after reconnect", "Change checkpoint recovery on restart"):
            facts = RouteFacts(text, True, True, 1, "normal")
            self.assertEqual(owner_summary(facts, CFG)["path"], "blocked")
            card = route(facts)
            self.assertTrue(card["execution"]["reserve_before_edit"])
            self.assertTrue(card["verification"]["independent_review_required"])
            self.assertEqual(card["assignments"][-1]["stage"], "review")
            read = owner_summary(RouteFacts(text, True, True, 1, "normal", read_only=True), CFG)
            self.assertEqual(read["path"], "investigate")
            self.assertTrue(read["future_review"])

    def test_restoring_a_numeric_sign_preserves_other_review_signals(self):
        objective = "Round an absolute magnitude to weeks, then restore the sign for display"
        for text in (objective, "Format the rounded number and restore its original sign.",
                     "Round magnitudes, then restore sign for short and long labels",
                     "Round the magnitude to the nearest week with half ties away from zero, "
                     "then restore the sign. Preserve default output."):
            facts = RouteFacts(text, True, True, 1, "normal")
            self.assertEqual(owner_summary(facts, CFG)["path"], "direct", text)
            self.assertNotIn("restore", route(facts)["risk_signals"])
        for text in ("Restore the sign", "Restore the sign-in flow after rounding a number",
                     "Round the corners and restore the sign.",
                     "Round a number and restore the signed package",
                     "Round and restore the sign of the document",
                     "Round the number, restore the sign and restore a snapshot",
                     "Round the absolute value and restore the sign. Restore sign.db from yesterday’s snapshot.",
                     "Round the number in the UI and restore sign.db from the last snapshot.",
                     "Round the number and restore the sign.csv file.",
                     "Round a decimal and restore the sign. Restore the sign.",
                     "Round the number. In a separate task restore the sign.",
                     "Round an absolute value then restore sign for display from an archive.",
                     objective + " and update the database", objective + " and change access rules"):
            facts = RouteFacts(text, True, True, 1, "normal")
            self.assertEqual(owner_summary(facts, CFG)["path"], "blocked", text)
        for facts in (RouteFacts(objective, True, True, 1, "high"),
                      RouteFacts(objective, True, True, 1, "normal", require_review=True)):
            self.assertEqual(owner_summary(facts, CFG)["path"], "blocked")
        self.assertEqual(owner_summary(RouteFacts(objective, False, False, 1, "unknown"), CFG)["path"],
                         "investigate")

    def test_direct_work_and_readonly_need_no_extra_agents(self):
        self.assertEqual(route()["execution"]["path"], "direct")
        self.assertEqual(route(session={}, models={})["execution"]["path"], "direct")
        for facts in [RouteFacts("Explain auth", True, True, 1, "high", read_only=True),
                      RouteFacts("Find a failure", False, True, 1, "unknown")]:
            result = route(facts, PACKETS)
            self.assertEqual(result["execution"]["path"], "investigate")
            self.assertFalse(result["assignments"])
            self.assertFalse(result["verification"]["independent_review_required"])
            self.assertEqual(result["verification"]["future_review"], facts.risk == "high")

    def test_parallel_ownership_and_slot_reduction(self):
        card = route(packets=PACKETS)
        self.assertEqual(card["execution"]["path"], "parallel")
        self.assertEqual([a["settings"]["model"] for a in card["assignments"]],
                         ["gpt-6.2-sol", "gpt-6.1-terra"])
        self.assertIn("integration", card["verification"]["checks"])
        for settings, expected in [({"launches": 1}, "delegate"), ({"launches": 0}, "direct"),
                                   ({"independent": False}, "direct"), ({"isolated_writes": False}, "direct")]:
            result = route(packets=PACKETS, session=dict(SESSION, **settings))
            self.assertEqual(result["execution"]["path"], expected)
            self.assertEqual(len(result["owner_assignments"])+len(result["assignments"]), 2)
        for alias in ["src", "SRC/API.PY", "src/api.py/nested"]:
            result = route(packets=[PACKETS[0], dict(PACKETS[1], paths=[alias])])
            self.assertEqual(result["execution"]["path"], "direct")
        for unsafe in ["../x", "/x", "src/./x", "src\\x", ".git/config", "a/*"]:
            with self.assertRaises(ValueError):
                route(packets=[dict(PACKETS[0], paths=[unsafe])])

    def test_owner_readiness_is_strict_packet_evidence_and_never_grants_authority(self):
        facts = RouteFacts("Fix the report filter", True, True, 1, "normal")
        session = dict(SESSION, operating_mode="economy", adapt_model=False, adapt_effort=False,
                       profiles={EXECUTOR: "neutral"})
        packet = dict(PACKETS[0], agent=EXECUTOR, owner_ready=True)
        for invalid in (None, "true", 1, 0, [], {}):
            with self.subTest(value=invalid), self.assertRaisesRegex(ValueError, "owner_ready"):
                route(facts, [dict(packet, owner_ready=invalid)], session)
        for change in (dict(paths=["../filters.py"]), dict(checks=[]), dict(agent="unknown")):
            with self.assertRaises(ValueError):
                route(facts, [dict(packet, **change)], session)
        for unknown in (dict(known_area=False), dict(acceptance_criteria=False), dict(risk="unknown"),
                        dict(read_only=True), dict(objective="Wait for my approval before editing.")):
            result = route(replace(facts, **unknown), [packet], session)
            self.assertEqual(result["execution"]["path"], "investigate")
            self.assertFalse(result["owner_assignments"])
            self.assertIn("no edits", result["verification"]["checks"])
        self.assertEqual(route(facts, [packet], dict(session, writable=False))["execution"]["path"], "blocked")
        unconfirmed = {k: v for k, v in session.items() if k != "writable"}
        for host, reason in ((unconfirmed, "Confirm write authority"),
                             (dict(session, profiles={EXECUTOR: "pinned"}), "pinned"),
                             (dict(session, active=None), "No spare launch")):
            result = route(facts, [packet], host)
            self.assertIn(reason, " ".join(result["execution"]["reasons"]))
            self.assertFalse(result["assignments"])
        shared = [packet, dict(packet, id="shared", paths=["SRC/API.PY"])]
        self.assertFalse(route(FACTS, shared, session)["assignments"])
        with self.assertRaisesRegex(ValueError, "at most two"):
            route(FACTS, shared + [PACKETS[1]], session)

    def test_budget_is_reserved_for_review_first(self):
        for args in [dict(launches=0), dict(fresh_review=False), dict(profiles={}),
                     dict(require_isolation=True), dict(writable=False)]:
            result = route(RISK, session=dict(SESSION, **args))
            self.assertEqual(result["execution"]["path"], "blocked")
            self.assertFalse(result["assignments"])
        result = route(RISK, [PACKETS[0]], session=dict(SESSION, launches=1))
        self.assertEqual([a["stage"] for a in result["assignments"]], ["review"])
        self.assertEqual(result["assignments"][0]["settings"], dict(CURRENT, effort="high"))
        self.assertTrue(result["verification"]["independent_review_required"])
        self.assertEqual(result["execution"]["path"], "direct")
        self.assertTrue(result["execution"]["reserve_before_edit"])

    def test_locks_profile_mismatches_and_no_cascading_modes(self):
        for args in [dict(profiles={BACK: "pinned"}), dict(profiles={}), dict(depth=1),
                     dict(active=dict(CURRENT, effort="ultra"))]:
            self.assertEqual(route(packets=PACKETS[:1], session=dict(SESSION, **args))["assignments"], [])
        locked = route(packets=PACKETS, session=dict(SESSION, adapt_model=False, adapt_effort=False))
        self.assertTrue(all(a["settings"] == CURRENT for a in locked["assignments"]))
        task = dict(PACKETS[0], work="deep")
        with self.assertRaises(ValueError):
            route(packets=[task])
        self.assertEqual(route(packets=[dict(task, funded_hypothesis=True)])["assignments"][0]["settings"]["effort"], "max")
        for key in ["adapt_model", "independent", "writable"]:
            with self.assertRaises(ValueError):
                route(session=dict(SESSION, **{key: 1}))

    def test_risk_cannot_be_downgraded_by_a_packet(self):
        result = route(RISK, [dict(PACKETS[0], work="repeat")])
        self.assertEqual([a["stage"] for a in result["assignments"]], ["review"])
        result = route(RouteFacts("Correct a heading and change authorization", True, True, 1, "low", "editorial"))
        self.assertTrue(result["verification"]["independent_review_required"])
        result = route(RouteFacts("Correct a heading in the security guide", True, True, 1, "low", "editorial"))
        self.assertFalse(result["verification"]["independent_review_required"])

    def test_freshness_config_and_host_binding(self):
        card = route(packets=PACKETS)
        self.assertEqual(revalidate(card, SESSION, MODELS, CFG, now=1199), card)
        for key, value in [("session_id", "s2"), ("task", "another"), ("writable", False)]:
            with self.assertRaises(ValueError):
                revalidate(card, dict(SESSION, **{key: value}), MODELS, CFG, now=950)
        for when in (899, 1201):
            with self.assertRaises(ValueError):
                revalidate(card, SESSION, MODELS, CFG, now=when)
        with self.assertRaises(ValueError):
            revalidate(card, SESSION, dict(MODELS, other=["high"]), CFG, now=940)
        edited = copy.deepcopy(card)
        edited["assignments"][0]["settings"]["model"] = "gpt-6.3-astra"
        with self.assertRaises(ValueError):
            revalidate(edited, SESSION, MODELS, CFG, now=940)

    def test_advice_never_enables_modes(self):
        for key, mode in (("long_running","persistent"), ("parallel_mode","ultra")):
            session = dict(SESSION, **{key: True})
            card = route(session=session)
            self.assertEqual(card["mode_advice"]["mode"], mode)
            self.assertFalse(card["mode_advice"]["activated"])
            self.assertFalse(card["assignments"])
            self.assertIsNone(route(session=dict(session, adapt_effort=False))["mode_advice"])

    def test_frozen_300_review_contracts_and_investigation_scope(self):
        from scripts.evaluate_astra import corpus
        for case in corpus()[0]:
            with self.subTest(case=case["id"]):
                facts = RouteFacts(case["objective"], **case["facts"])
                card = route(facts)
                checks = card["verification"]
                self.assertEqual(checks["future_review"] or checks["independent_review_required"],
                                 case["expected"]["card_review"])
                self.assertEqual(card["execution"]["path"] == "investigate",
                                 case["expected"]["card_kind"] == "investigation")

    def test_all_300_owner_summaries_preserve_checks_and_review_without_dispatch(self):
        from scripts.evaluate_astra import corpus
        cases, _ = corpus()
        self.assertEqual(len(cases), 300)
        for case in cases:
            with self.subTest(case=case["id"]):
                facts = RouteFacts(case["objective"], **case["facts"])
                summary = owner_summary(facts, CFG)
                full = route(facts, session={}, models={})
                self.assertEqual(summary, dict(schema_version=3, path=full["execution"]["path"],
                                               reasons=full["execution"]["reasons"], **full["verification"]))
                expected = case["expected"]
                if expected["card_kind"] == "investigation":
                    self.assertEqual(summary["path"], "investigate")
                    self.assertIn("no edits", summary["checks"])
                elif expected["card_review"]:
                    self.assertEqual(summary["path"], "blocked")
                else:
                    self.assertEqual(summary["path"], "direct")

    def test_read_only_override_and_missing_capability(self):
        with self.assertRaises(ValueError):
            route(packets=[dict(PACKETS[0], override=dict(model="missing"))])
        self.assertFalse(route(packets=PACKETS[1:], session=dict(SESSION, image_models=[]))["assignments"])
        self.assertFalse(route(packets=[dict(PACKETS[0], agent="laneorchestrator-voltagent-debugger")])["assignments"])

    def test_reserved_worker_id_and_sensitive_scope(self):
        with self.assertRaises(ValueError):
            route(packets=[dict(PACKETS[0], id="owner")])
        for text in ("Change privacy controls", "Change user access rules", "Alter stored account balances"):
            result = route(RouteFacts(text, True, True, 1, "normal"))
            self.assertTrue(result["verification"]["independent_review_required"], text)

    def test_diagnosis_can_use_one_read_only_specialist_but_never_a_writer(self):
        diagnosis = RouteFacts("Diagnose intermittent crash", True, True, 1, "normal", read_only=True)
        request = dict(id="trace", work="diagnosis", agent=BACK, reason="Isolate traces", checks=["Trace"])
        result = route(diagnosis, [request])
        self.assertEqual(result["execution"]["path"], "delegate")
        self.assertFalse(result["assignments"][0]["write"])
        self.assertFalse(route(diagnosis, PACKETS)["assignments"])
        self.assertFalse(route(diagnosis, [dict(request, work="code")])["assignments"])
        restricted = dict(SESSION, writable=False, require_isolation=True, read_only_enforced=False)
        self.assertEqual(route(diagnosis, [request], restricted)["execution"]["path"], "investigate")
        restricted["read_only_enforced"] = True
        self.assertEqual(route(diagnosis, [request], restricted)["execution"]["path"], "delegate")
