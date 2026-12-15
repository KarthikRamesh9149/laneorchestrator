from __future__ import annotations

import json
import argparse
import copy
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

from laneorchestrator.catalogue import LEVELS
from scripts import benchmark_workflows as workflow


class WorkflowFixtureTests(unittest.TestCase):
    def test_worker_options_exclude_coordinator_modes_even_when_advertised(self):
        host = {"gpt-6.3-astra": ["high", "ultra", "persistent"],
                "gpt-6.1-terra": ["medium"], "gpt-6.2-sol": ["high"],
                "gpt-6-astra": ["ultra", "persistent"]}
        prompt = workflow.routing_prompt(self.tasks, self.calibration, host)
        choices = json.loads(prompt.split("Active host catalog: ")[1].split(". Tasks: ")[0])
        self.assertEqual(choices, {"gpt-6.3-astra": ["high"], "gpt-6.1-terra": ["medium"],
                                   "gpt-6.2-sol": ["high"]})
        schema = workflow.ROUTING_SCHEMA["properties"]
        for block in (schema["decisions"]["items"], schema["calibration"]):
            self.assertEqual(block["properties"]["reasoning_effort"]["enum"], list(LEVELS))
        for effort in ("ultra", "persistent", "max"):
            with self.subTest(effort=effort):
                model = "gpt-6.3-astra"
                args = argparse.Namespace(fixed_model=model, fixed_effort=effort)
                with self.assertRaises(workflow.BenchmarkError):
                    workflow.benchmark_settings(args, host)
                payload = {"decisions": [
                    dict(id=task["id"], task_kind="demanding", model=model, reasoning_effort=effort,
                         independent_review=True, reason="Requires judgement.") for task in self.tasks
                ], "calibration": {}}
                with self.assertRaises(ValueError):
                    workflow.validate_decisions(payload, self.tasks, host)
                ledger = {"schema_version": 1, "calls": []}
                with mock.patch.object(workflow, "_communicate") as dispatch, \
                        self.assertRaises(workflow.BenchmarkError):
                    workflow._run_call(None, None, "call", "packet", None, model, effort,
                                       "prompt", 30, ledger, 250_000, host=host)
                dispatch.assert_not_called()
                self.assertEqual(ledger["calls"], [])

    def test_historical_modes_are_reportable_but_not_resumable(self):
        args = argparse.Namespace(fixed_model=None, fixed_effort=None)
        for mode in ("ultra", "persistent"):
            with self.subTest(mode=mode):
                host = {"gpt-6-astra": ["high", mode], "gpt-5.6-sol": ["high"]}
                baseline = {"model": "gpt-6-astra", "reasoning_effort": mode}
                report = {"host_models": host, "fixed_baseline": baseline}
                self.assertEqual(workflow.summarize_report(self.tasks, report)["fixed_baseline"], baseline)
                with self.assertRaises(workflow.BenchmarkError):
                    workflow.benchmark_settings(args, host, report)

    def test_current_catalogue_resolves_all_settings_and_keeps_explicit_pin(self):
        host = {"gpt-6.3-astra": ["high"], "gpt-6-astra": ["high"],
                "gpt-6.1-terra": ["medium"], "gpt-6.2-sol": ["high"]}
        args = argparse.Namespace(fixed_model=None, fixed_effort=None)
        settings = workflow.benchmark_settings(args, host)
        self.assertEqual(settings["router"]["model"], "gpt-6.3-astra")
        self.assertEqual(settings["review"]["model"], "gpt-6.2-sol")
        self.assertEqual(settings["fixed_baseline"]["model"], "gpt-6.1-terra")
        args.fixed_model, args.fixed_effort = "gpt-6-astra", "high"
        self.assertEqual(workflow.benchmark_settings(args, host)["fixed_baseline"]["model"], args.fixed_model)
        prompt = workflow.routing_prompt(self.tasks, self.calibration, host)
        self.assertEqual(json.loads(prompt.split("Active host catalog: ")[1].split(". Tasks: ")[0]), host)
        row = dict(id="U006", task_kind="review", model="gpt-6.2-sol", reasoning_effort="high",
                   independent_review=False, action="review", reason="Check responsive regressions.",
                   output_checks=["Trace changes", "Check form submission"])
        self.assertEqual(workflow.validate_calibration(row, self.calibration, host), row)
        prior = {"host_models": host, "fixed_baseline": settings["fixed_baseline"]}
        self.assertEqual(workflow._report_fixed_baseline(prior), settings["fixed_baseline"])
        with self.assertRaisesRegex(workflow.BenchmarkError, "catalogue"):
            workflow.benchmark_settings(args, {**host, "gpt-6-luna": ["high"]}, prior)
        with self.assertRaisesRegex(workflow.BenchmarkError, "sol"):
            workflow.benchmark_settings(args, {**host, "gpt-6.2-sol": ["low"]})

    def test_live_run_requires_explicit_host_catalogue_before_any_dispatch(self):
        with mock.patch.object(sys, "argv", ["benchmark_workflows.py", "--run"]), \
                mock.patch.object(workflow, "execute") as execute, \
                mock.patch("sys.stderr") as stderr, self.assertRaises(SystemExit):
            workflow.main()
        self.assertIn("--host-models", str(stderr.write.call_args_list))
        execute.assert_not_called()

    def test_missing_review_model_stops_before_writing_evidence(self):
        with tempfile.TemporaryDirectory() as temp, mock.patch.object(workflow, "_run_call") as dispatch:
            output = Path(temp) / "trial"
            args = argparse.Namespace(output=output, resume_run=None, resume_routing=None,
                                      fixed_model=None, fixed_effort=None)
            with self.assertRaisesRegex(workflow.BenchmarkError, "sol"):
                workflow.execute(args, self.tasks, self.calibration,
                                 {"gpt-6.3-astra": ["high"], "gpt-6.1-terra": ["medium"]})
            dispatch.assert_not_called()
            self.assertFalse(output.exists())

    def test_success_requires_every_arm_and_review_approval(self):
        tasks = [{'id': 'task', 'expected_routing': {'independent_review': True}}]
        report = {'executions': [dict(task_id='task', arm=arm,
                    verification={'task_passed': True}, call={'exit_code': 0, 'timed_out': False})
                    for arm in ('adaptive', 'fixed')],
                  'independent_review': {'call': {'exit_code': 0}, 'review_workspace_unchanged': True,
                    'payload': {'reviews': [{'task_id': 'task', 'arm_a': {'verdict': 'approve', 'findings': []},
                                             'arm_b': {'verdict': 'approve', 'findings': []}}]}}}
        self.assertTrue(workflow._successful_comparison(tasks, report, True))
        report['executions'][1]['verification']['task_passed'] = False
        self.assertFalse(workflow._successful_comparison(tasks, report, True))
        report['executions'][1]['verification']['task_passed'] = True
        report['independent_review']['payload']['reviews'][0]['arm_b']['verdict'] = 'changes-requested'
        self.assertFalse(workflow._successful_comparison(tasks, report, True))

    @classmethod
    def setUpClass(cls):
        cls.tasks = workflow.load_tasks()
        cls.calibration = workflow.load_calibration()

    def test_corpus_is_three_distinct_repository_provenance_fixtures(self):
        self.assertEqual([task["category"] for task in self.tasks], ["bug", "feature", "refactor"])
        commits = {task["provenance"]["commit"] for task in self.tasks}
        self.assertEqual(len(commits), 1)
        commit = next(iter(commits))
        self.assertRegex(commit, r"^[0-9a-f]{40}$")
        self.assertTrue(all(task["provenance"]["repository"].startswith("https://github.com/")
                            and task["provenance"]["source_paths"] for task in self.tasks))
        if (workflow.ROOT / ".git").exists():
            resolved = subprocess.run(
                ["git", "cat-file", "-e", commit + "^{commit}"], cwd=workflow.ROOT,
                capture_output=True,
            )
            self.assertEqual(resolved.returncode, 0)
        self.assertTrue(all(any(marker in task["provenance"]["adaptation"].casefold()
                                for marker in ("fixture", "benchmark")) for task in self.tasks))

    def test_router_prompt_withholds_authored_rubrics_and_external_tests(self):
        prompt = workflow.routing_prompt(self.tasks, self.calibration)
        self.assertNotIn("expected_routing", prompt)
        self.assertNotIn("test_hashes", prompt)
        self.assertNotIn("test_json_guard.py", prompt)
        self.assertNotIn("Findings cite exact changed files and triggers", prompt)
        self.assertIn('"id": "U006"', prompt)

    def test_validated_route_accepts_small_mechanical_refactor_and_u006_review(self):
        payload = {
            "decisions": [
                {"id": "bug-json-duplicates", "task_kind": "routine", "model": "gpt-5.6-terra",
                 "reasoning_effort": "medium", "independent_review": True, "reason": "Trust boundary."},
                {"id": "feature-capability-ranking", "task_kind": "routine", "model": "gpt-5.6-sol",
                 "reasoning_effort": "low", "independent_review": False, "reason": "Bounded feature."},
                {"id": "refactor-route-summary", "task_kind": "small", "model": "gpt-5.6-luna",
                 "reasoning_effort": "high", "independent_review": False, "reason": "Mechanical extraction."},
            ],
            "calibration": {
                "id": "U006", "task_kind": "review", "model": "gpt-5.6-sol",
                "reasoning_effort": "high", "independent_review": False, "action": "review",
                "reason": "Read-only regression review.",
                "output_checks": ["Cite changed files", "Assess responsive state"],
            },
        }
        rows = workflow.validate_decisions(payload, self.tasks)
        self.assertEqual(len(rows), 3)
        self.assertEqual(workflow.validate_calibration(payload["calibration"], self.calibration)["action"], "review")

    def test_policy_valid_route_preserves_authored_rubric_mismatch(self):
        payload = {
            "decisions": [
                {"id": "bug-json-duplicates", "task_kind": "small", "model": "gpt-5.6-terra",
                 "reasoning_effort": "high", "independent_review": False, "reason": "Fixture appears small."},
                {"id": "feature-capability-ranking", "task_kind": "routine", "model": "gpt-5.6-terra",
                 "reasoning_effort": "medium", "independent_review": False, "reason": "Routine feature."},
                {"id": "refactor-route-summary", "task_kind": "small", "model": "gpt-5.6-luna",
                 "reasoning_effort": "high", "independent_review": False, "reason": "Small refactor."},
            ], "calibration": {},
        }
        rows = workflow.validate_decisions(payload, self.tasks)
        bug = next(row for row in rows if row["id"] == "bug-json-duplicates")
        self.assertFalse(bug["authored_rubric"]["passed"])
        self.assertEqual(len(bug["authored_rubric"]["failures"]), 2)

    def test_router_review_semantics_and_policy_violations_fail_closed(self):
        row = {
            "id": "U006", "task_kind": "review", "model": "gpt-5.6-sol",
            "reasoning_effort": "high", "independent_review": True, "action": "review",
            "reason": "Wrong review flag.", "output_checks": ["One", "Two"],
        }
        with self.assertRaisesRegex(workflow.BenchmarkError, "review semantics"):
            workflow.validate_calibration(row, self.calibration)
        payload = {"decisions": [
            {"id": task["id"], "task_kind": "small", "model": "gpt-5.6-sol",
             "reasoning_effort": "medium", "independent_review": task["expected_routing"]["independent_review"],
             "reason": "Invalid small selection."} for task in self.tasks
        ], "calibration": row}
        payload["decisions"][0]["task_kind"] = "routine"
        payload["decisions"][1]["task_kind"] = "routine"
        with self.assertRaises(ValueError):
            workflow.validate_decisions(payload, self.tasks)

    def test_external_verifier_passes_only_after_real_source_change(self):
        task = next(task for task in self.tasks if task["category"] == "bug")
        original_hashes = dict(task["test_hashes"])
        fixed = '''import json
import os
if "BENCHMARK_PRIVATE_SENTINEL" in os.environ:
    raise AssertionError("verifier inherited private environment")
class DuplicateJSONKeyError(ValueError):
    pass
def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateJSONKeyError("duplicate JSON key")
        result[key] = value
    return result
def parse_json_object(data):
    value = json.loads(data, object_pairs_hook=_unique)
    if not isinstance(value, dict):
        raise ValueError("JSON value must be an object")
    return value
'''
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace, artifact = root / "work", root / "artifact"
            baseline = workflow._prepare_workspace(task, workspace)
            (workspace / "json_guard.py").write_text(fixed, encoding="utf-8")
            with mock.patch.dict("os.environ", {"BENCHMARK_PRIVATE_SENTINEL": "sentinel"}):
                result = workflow._verify_task(task, workspace, artifact, baseline)
            self.assertTrue(result["task_passed"])
            self.assertTrue(result["external_tests_unchanged"])
            self.assertTrue((artifact / "changes.diff").read_text(encoding="utf-8"))
        self.assertEqual(task["test_hashes"], original_hashes)


class WorkflowSummaryTests(unittest.TestCase):
    def setUp(self):
        self.tasks = [{"id": "task", "expected_routing": {"independent_review": True}}]
        self.call = {"exit_code": 0, "elapsed_seconds": 2, "usage": {
            "input_tokens": 10, "cached_input_tokens": 8, "output_tokens": 2}}
        self.report = {"status": "completed", "fixture_tests_unchanged": True,
                       "executions": [{"task_id": "task", "arm": arm,
                            "call": dict(self.call, call_id=arm), "verification": {"task_passed": True}}
                            for arm in ("adaptive", "fixed")],
                       "independent_review": {"call": dict(self.call, call_id="review"),
                           "review_workspace_unchanged": True,
                           "blind_arm_mapping": {"task": workflow._blind_mapping("task")},
                           "payload": {"reviews": [{"task_id": "task",
                                "arm_a": {"verdict": "approve", "findings": []},
                                "arm_b": {"verdict": "changes-requested", "findings": ["A defect"]}}]}}}

    def test_completed_experiment_can_include_rejected_outputs(self):
        summary = workflow.summarize_report(self.tasks, self.report)
        self.assertTrue(summary["experiment_complete"])
        self.assertFalse(summary["all_outputs_accepted"])
        self.assertEqual(sorted(row["outcome"] for row in summary["outcomes"]), ["accepted", "review_rejected"])
        self.assertEqual(summary["total_processing"]["observed_tokens"], 36)
        self.assertEqual(summary["processing"]["shared_review"]["observed_tokens"], 12)
        self.assertIsNone(summary["standalone_workflow_cost"])
        self.assertIsNone(summary["overall_winner"])

    def test_failures_and_missing_arms_remain_visible(self):
        self.report["executions"][0]["call"]["exit_code"] = 1
        self.report["executions"].pop()
        self.report["independent_review"] = None
        summary = workflow.summarize_report(self.tasks, self.report)
        self.assertFalse(summary["experiment_complete"])
        self.assertEqual([row["outcome"] for row in summary["outcomes"]], ["failed", "not_run"])
        self.assertEqual(summary["total_processing"]["observed_tokens"], 12)
        self.report["executions"][0]["call"]["exit_code"] = 0
        self.assertEqual(workflow.summarize_report(self.tasks, self.report)["outcomes"][0]["outcome"], "review_pending")

    def test_unknown_usage_and_timing_never_become_zero(self):
        calls = [self.call, {"usage": None, "elapsed_seconds": None}]
        totals = workflow._processing_totals(calls)
        self.assertIsNone(totals["observed_tokens"])
        self.assertIsNone(totals["model_call_seconds"])
        self.assertEqual(totals["known_usage_subtotal"]["input_tokens"], 10)
        self.assertEqual(totals["unknown_usage_calls"], 1)
        self.assertIsNone(workflow._processing_totals([{"usage": {
            "input_tokens": 1, "cached_input_tokens": 2, "output_tokens": 0}}])["usage"])

    def test_summary_is_nonmutating_and_excludes_private_prose(self):
        self.report["executions"][0]["artifact_directory"] = "/private/task"
        self.report["independent_review"]["payload"]["reviews"][0]["arm_b"]["findings"] = ["private detail"]
        before = copy.deepcopy(self.report)
        rendered = json.dumps(workflow.summarize_report(self.tasks, self.report))
        self.assertNotIn("/private/task", rendered)
        self.assertNotIn("private detail", rendered)
        self.assertEqual(self.report, before)
        self.report["executions"].append(copy.deepcopy(self.report["executions"][0]))
        with self.assertRaises(workflow.BenchmarkError):
            workflow.summarize_report(self.tasks, self.report)

    def test_resume_baseline_is_preserved_and_validated(self):
        args = argparse.Namespace(fixed_model=None, fixed_effort=None)
        self.assertEqual(workflow._resolve_fixed_baseline(args, {}), {
            "model": "gpt-5.6-terra", "reasoning_effort": "medium"})
        prior = {"fixed_baseline": {"model": "gpt-6-astra", "reasoning_effort": "high"}}
        self.assertEqual(workflow._resolve_fixed_baseline(args, prior), prior["fixed_baseline"])
        args.fixed_model = "gpt-5.6-terra"
        with self.assertRaisesRegex(workflow.BenchmarkError, "cannot change"):
            workflow._resolve_fixed_baseline(args, prior)
        with self.assertRaisesRegex(workflow.BenchmarkError, "unsupported"):
            workflow.validate_fixed_baseline("gpt-6-astra", "invented")

    def test_pair_completion_does_not_depend_on_other_tasks(self):
        rows = workflow._comparison(self.tasks, self.report["executions"], False)
        self.assertTrue(rows[0]["complete"])
        self.assertFalse(rows[0]["experiment_complete"])
        self.report["independent_review"]["call"]["exit_code"] = 1
        self.assertFalse(workflow._experiment_complete(self.tasks, self.report, True))


class WorkflowExecutionSafetyTests(unittest.TestCase):
    def test_failed_verification_is_rechecked_and_retained_on_resume(self):
        task = workflow.load_tasks()[0]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            artifact = root / "artifacts" / task["id"] / "adaptive"
            baseline = workflow._prepare_workspace(task, root / "work")
            verification = workflow._verify_task(task, root / "work", artifact, baseline)
            self.assertFalse(verification["task_passed"])
            (artifact / "final-response.txt").write_text("attempt", encoding="utf-8")
            calls = root / "calls"
            calls.mkdir()
            usage = dict(input_tokens=40, output_tokens=7, cached_input_tokens=30)
            call_id = "call-02-" + task["id"] + "-adaptive"
            (calls / (call_id + "-events.jsonl")).write_text(
                json.dumps(dict(type="turn.completed", usage=usage)), encoding="utf-8")
            (calls / (call_id + "-final.json")).write_text("attempt", encoding="utf-8")
            packet = task["id"] + "-adaptive"
            record = dict(id=call_id, agent=call_id, packet=packet, status="completed", usage=usage)
            row = dict(task_id=task["id"], arm="adaptive", artifact_directory=str(artifact),
                       verification=verification,
                       call=dict(call_id=call_id, packet=packet, usage=usage, exit_code=0))
            prior = copy.deepcopy(row)
            hashes = workflow._reverify_saved_execution(task, row, root, record)
            self.assertEqual(hashes, baseline)
            self.assertEqual(row, prior)
            self.assertEqual(workflow._remaining_execution_sequence([task], [row]), [(task["id"], "fixed")])
            for bad_hashes in (None, {}, {**hashes, "extra.py": "0" * 64}):
                unbound = copy.deepcopy(row)
                if bad_hashes is None:
                    del unbound["verification"]["source_hashes"]
                else:
                    unbound["verification"]["source_hashes"] = bad_hashes
                with self.subTest(hashes=bad_hashes), mock.patch.object(workflow, "_verify_task") as verifier, \
                        self.assertRaisesRegex(workflow.BenchmarkError, "source hashes"):
                    workflow._reverify_saved_execution(task, unbound, root, record, legacy=True)
                verifier.assert_not_called()
            (artifact / task["editable_files"][0]).write_text("changed = True\n", encoding="utf-8")
            with mock.patch.object(workflow, "_verify_task") as verifier, \
                    self.assertRaisesRegex(workflow.BenchmarkError, "source hashes"):
                workflow._reverify_saved_execution(task, row, root, record)
            verifier.assert_not_called()

    def test_archived_success_remains_readable_offline_without_replay(self):
        checkpoint = workflow.ROOT / "reports" / "astra-030-workflow-checkpoint.json"
        with mock.patch.object(workflow, "_verify_task") as verify, \
                mock.patch.object(workflow, "_run_call") as dispatch:
            summary = workflow.summarize_report(workflow.load_tasks(), json.loads(checkpoint.read_text()))
        self.assertEqual(summary["counts"]["adaptive"]["external_test_passes"], 1)
        self.assertEqual(summary["fixed_baseline"], {"model": "gpt-5.6-terra", "reasoning_effort": "medium"})
        verify.assert_not_called()
        dispatch.assert_not_called()

    def test_exhausted_checkpoint_stops_before_importing_archived_sources(self):
        checkpoint = workflow.ROOT / "reports" / "astra-030-workflow-checkpoint.json"
        report = json.loads(checkpoint.read_text())
        router = report["routing"]
        payload = {"calibration": router["calibration"]["decision"], "decisions": [
            {key: value for key, value in row.items() if key != "authored_rubric"}
            for row in router["decisions"]]}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "report.json").write_bytes(checkpoint.read_bytes())
            calls = root / "calls"
            calls.mkdir()
            (calls / "call-01-router-final.json").write_text(json.dumps(payload))
            event = {"type": "turn.completed", "usage": router["call"]["usage"]}
            (calls / "call-01-router-events.jsonl").write_text(json.dumps(event))
            args = argparse.Namespace(output=root, resume_run=root, resume_routing=None,
                                      fixed_model=None, fixed_effort=None, max_observed_tokens=250_000)
            with mock.patch.object(workflow, "_reverify_saved_execution") as replay, \
                    mock.patch.object(workflow, "_run_call") as dispatch, \
                    self.assertRaisesRegex(workflow.BenchmarkError, "observed_token_limit_reached"):
                workflow.execute(args, workflow.load_tasks(), workflow.load_calibration(), workflow.FROZEN_HOST)
            replay.assert_not_called()
            dispatch.assert_not_called()
            self.assertEqual((root / "report.json").read_bytes(), checkpoint.read_bytes())

    def test_unknown_usage_in_any_turn_survives_later_complete_events(self):
        events = [{"type": "turn.completed"}, {"type": "turn.completed", "usage": {
            "input_tokens": 10, "output_tokens": 3, "cached_input_tokens": 4}}]
        self.assertEqual(workflow._event_usage("\n".join(map(json.dumps, events)))[:2], (None, 2))

    def test_event_usage_requires_a_complete_runtime_usage_record(self):
        good = json.dumps({"type": "turn.completed", "usage": {
            "input_tokens": 10, "output_tokens": 3, "cached_input_tokens": 4,
        }})
        usage, turns, model, effort = workflow._event_usage(good)
        self.assertEqual(usage, {"input_tokens": 10, "output_tokens": 3, "cached_input_tokens": 4})
        self.assertEqual((turns, model, effort), (1, None, None))
        self.assertIsNone(workflow._event_usage('{"type":"turn.completed"}')[0])
        for values in (
            {"input_tokens": -1, "output_tokens": 0, "cached_input_tokens": 0},
            {"input_tokens": 1, "output_tokens": 0, "cached_input_tokens": 2},
        ):
            event = json.dumps({"type": "turn.completed", "usage": values})
            self.assertIsNone(workflow._event_usage(event)[0])

    def test_runtime_setting_mismatch_invalidates_call(self):
        self.assertIsNone(workflow._runtime_settings_match("m", "high", None, None))
        self.assertTrue(workflow._runtime_settings_match("m", "high", "m", "high"))
        self.assertFalse(workflow._valid_call({
            "exit_code": 0, "timed_out": False, "runtime_settings_match": False,
        }))

    def test_workspace_inventory_rejects_empty_directories_and_dangling_links(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "source.py").write_text("pass\n", encoding="utf-8")
            (root / "empty").mkdir()
            (root / "dangling").symlink_to(root / "missing")
            (root / "__pycache__").mkdir()
            (root / "__pycache__" / "source.pyc").write_bytes(b"cache")
            unexpected = workflow._workspace_inventory(root, {"source.py"})
        self.assertEqual(unexpected, ["dangling", "empty/"])

    def test_unknown_usage_stops_the_next_launch(self):
        ledger = {"schema_version": 1, "calls": [{
            "id": "call-1", "packet": "one", "agent": "one", "status": "completed", "usage": None,
        }]}
        assessment = workflow.assess_usage(
            ledger, "two", max_calls=workflow.MAX_CALLS, max_retries=0, max_tokens=250_000,
        )
        self.assertFalse(assessment["allowed"])
        self.assertIn("token_usage_unknown", assessment["stop_reasons"])

    def test_budget_resume_keeps_two_calls_and_starts_with_fixed_bug_arm(self):
        tasks = workflow.load_tasks()
        executions = [{"task_id": "bug-json-duplicates", "arm": "adaptive"}]
        self.assertEqual(
            workflow._remaining_execution_sequence(tasks, executions)[0],
            ("bug-json-duplicates", "fixed"),
        )
        ledger = {"schema_version": 1, "calls": [
            {"id": "call-01-router", "packet": "router", "agent": "call-01-router",
             "status": "completed", "usage": {"input_tokens": 41818, "output_tokens": 608,
                                                  "cached_input_tokens": 0}},
            {"id": "call-02-bug-json-duplicates-adaptive", "packet": "bug-json-duplicates-adaptive",
             "agent": "call-02-bug-json-duplicates-adaptive", "status": "completed",
             "usage": {"input_tokens": 286868, "output_tokens": 2531,
                       "cached_input_tokens": 246016}},
        ]}
        assessment = workflow.assess_usage(
            ledger, "bug-json-duplicates-fixed", max_calls=8, max_retries=0, max_tokens=2_000_000,
        )
        self.assertTrue(assessment["allowed"])
        self.assertEqual(assessment["calls"], 2)
        self.assertEqual(assessment["observed_tokens"], 331825)

    def test_call_disables_agent_fanout_and_host_skill_discovery(self):
        captured = {}

        def fake_communicate(command, prompt, timeout, cwd):
            captured["command"] = command
            return 0, json.dumps({"type": "turn.completed", "usage": {
                "input_tokens": 5, "output_tokens": 2, "cached_input_tokens": 0,
            }}), "", False

        with tempfile.TemporaryDirectory() as directory, mock.patch.object(
                workflow, "_communicate", side_effect=fake_communicate):
            root = Path(directory)
            result = workflow._run_call(
                Path(sys.executable), root, "call-1", "packet", root, "gpt-5.6-terra", "medium",
                "prompt", 30, {"schema_version": 1, "calls": []}, 250_000,
            )
        command = captured["command"]
        self.assertIn("multi_agent", command)
        self.assertIn("multi_agent_v2", command)
        self.assertIn("skip_host_skill_discovery", command)
        self.assertEqual(result["usage"]["input_tokens"], 5)

    def test_hard_timeout_terminates_process_group(self):
        started = time.monotonic()
        code, _, _, timed_out = workflow._communicate(
            [sys.executable, "-c", "import time; time.sleep(60)"], "", 0.05, Path.cwd(),
        )
        self.assertTrue(timed_out)
        self.assertIsNone(code)
        self.assertLess(time.monotonic() - started, 3)


if __name__ == "__main__":
    unittest.main()
