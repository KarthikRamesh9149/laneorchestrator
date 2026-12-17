"""Exercise the actual CLI envelope and local accounting without model calls."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import subprocess
import sys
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

    def test_skill_without_flags_runs_v3_from_any_workspace(self):
        skill = Path(__file__).resolve().parents[1] / "skills" / "laneorchestrator"
        if os.name == "posix":
            linked = self.home / "skill"
            linked.symlink_to(skill, target_is_directory=True)
            skill = linked
        def run(*options, status=0):
            result = subprocess.run(
                [sys.executable, "-B", str(skill / "scripts" / "orchestrate.py"),
                 "--objective", "Repair a payment retry", "--json", *options],
                cwd=self.home, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, status, result.stderr)
            return json.loads(result.stdout)
        self.assertEqual(run()["data"]["route_card"]["execution"]["path"], "investigate")
        facts = ["--known-area", "--acceptance-criteria", "--risk-assessment", "normal"]
        self.assertEqual(run(*facts)["data"]["route_card"]["execution"]["path"], "blocked")
        for flags in ([], ["--v3"]):
            card = run(*facts, *self.host, *flags)["data"]["route_card"]
            self.assertEqual(card["schema_version"], 3)
            self.assertTrue(card["execution"]["reserve_before_edit"])
            self.assertEqual(card["assignments"][0]["stage"], "review")
        self.assertFalse(run("--legacy", status=2)["ok"])

    def test_brief_decision_is_compact_private_and_cannot_authorise_a_launch(self):
        from laneorchestrator.dispatch import checked_card
        obj = "Repair formatting in " + "private-term " * 50
        with patch("laneorchestrator.cli._orchestration_candidates", side_effect=AssertionError):
            data = self.cli(*self.scope, obj, "--files", "1", "--brief")
        self.assertEqual(set(data), {"summary"})
        summary = data["summary"]
        self.assertEqual(summary["schema_version"], 3)
        self.assertEqual(summary["path"], "direct")
        self.assertFalse(summary["independent_review_required"])
        self.assertFalse(summary["future_review"])
        self.assertIn("Confirm write authority before editing", summary["reasons"])
        self.assertNotIn("private-term", json.dumps(summary))
        self.assertLess(len(json.dumps(summary)), 360)
        with self.assertRaises(ValueError):
            checked_card(summary, "sample")
        self.assertFalse((self.home / "laneorchestrator").exists())

    def test_plan_only_stops_a_guarded_write_and_preserves_future_review(self):
        for objective, review in (("Give me a brief plan only for pagination.", False),
                                  ("$laneorchestrator Give me a plan only for adding pagination to the list. "
                                   "Identify which files would change, what could break and how to verify it.", False),
                                  ("Do not make changes without my approval.", False),
                                  ("Update plan(). Plan returns a list. Give me a plan before editing.", False),
                                  ("Update plan(). Plan returns a list. Wait for my approval.", False),
                                  ("Change payment retries. Draft a plan first.", True),
                                  ("Use $laneorchestrator to plan only how to handle payment retries.", True),
                                  ("Use $laneorchestrator to plan a database migration and identify "
                                   "what needs independent review.", True),
                                  ("Use $laneorchestrator to check whether two coding tasks can run "
                                   "in parallel within my budget.", False),
                                  ("Given this budget, can we run both jobs in parallel?", False),
                                  ("How many calls do I have left?", False),
                                  ("Do not launch any workers. What is our budget?", False),
                                  ("Use $laneorchestrator --v3 to check whether two coding tasks can run "
                                   "in parallel within my budget.", False),
                                  ("No changes yet. Explain how to handle payment retries.", True)):
            result = self.cli(*self.scope, objective, "--files", "1", "--brief",
                              "--require-direct", status=1)["summary"]
            self.assertEqual(result["path"], "investigate")
            self.assertEqual(result["future_review"], review)
            self.assertFalse(result["independent_review_required"])
            self.assertIn("no edits", result["checks"])
        self.assertFalse((self.home / "laneorchestrator").exists())

    def test_brief_conflict_tells_the_caller_which_option_to_remove_without_echoing_values(self):
        for flag in ("--context", "--agents-root", "--session", "--host-models", "--assignments"):
            stream = io.StringIO()
            with self.subTest(flag=flag), redirect_stdout(stream):
                rc = main([*self.scope, "Inspect only", "--brief", "--read-only-task", flag, "private-data"])
                self.assertEqual(rc, 2)
                self.assertIn("--brief", stream.getvalue())
                self.assertIn(flag, stream.getvalue())
                self.assertNotIn("private-data", stream.getvalue())

    def test_brief_refuses_legacy_and_dispatch_inputs(self):
        for flags in ([], ["--legacy"], ["--v3", "--session", self.session],
                      ["--v3", "--host-models", self.models], ["--v3", "--assignments", self.packets],
                      ["--v3", "--context", "file"], ["--v3", "--agents-root", "."]):
            with self.subTest(flags=flags):
                self.cli("orchestrate", "--brief", "--objective", "Set filters", *flags, status=2)

    def test_require_direct_stops_the_shell_and_preserves_review_evidence(self):
        for obj, flags, path in [
            ("Change invoice totals", [], "blocked"),
            ("Compute estimates", ["--require-independent-review"], "blocked"),
            ("Describe the current format", ["--read-only-task"], "investigate"),
            ("Describe account deletion", ["--read-only-task"], "investigate"),
        ]:
            with self.subTest(obj=obj), patch("laneorchestrator.focus.source_view",
                                               side_effect=AssertionError("read after stop")):
                args = [*self.scope, obj, *flags, "--brief", "--require-direct"]
                result = io.StringIO()
                with redirect_stdout(result):
                    self.assertEqual(main([*args, "--focus", "name"]), 1)
                self.assertIn("v3 " + path + " | STOP", result.getvalue())
                self.assertIn("no edits", result.getvalue())
                self.assertIn("do not rephrase", result.getvalue())
                self.assertNotIn(obj, result.getvalue())
                summary = self.cli(*args, status=1)["summary"]
                self.assertEqual(summary, self.cli(*args[:-1])["summary"])
                self.assertEqual(summary["path"], path)
                if path == "blocked":
                    self.assertTrue(summary["independent_review_required"])

    def test_require_direct_cannot_turn_an_invalid_request_into_an_admission(self):
        self.cli(*self.scope, "Add sorting", "--require-direct", status=2)
        self.cli("orchestrate", "--objective", "Add sorting", "--brief", "--require-direct", status=2)
        args = [*self.scope, "Add sorting", "--brief", "--require-direct"]
        self.assertEqual(self.cli(*args)["summary"]["path"], "direct")
        self.cli(*args, "--session", self.session, status=2)

    def test_repeated_route_facts_cannot_replace_stricter_inputs(self):
        for flags in (
            ["--obj", "Lower priority"], ["--risk-assessment=low"],
            ["--change-scope", "behavior", "--change-scope=editorial"],
            ["--files", "9", "--files", "1"], ["--mode", "quality", "--mode=fast"],
            ["--user-preference=keep settings", "--user-preference=choose"],
            ["--focus", "first", "--focus=second"],
        ):
            with self.subTest(flags=flags):
                self.cli(*self.scope, "Review invoices", "--brief", "--require-direct", *flags, status=2)
        self.cli(*self.scope, "Review invoices", "--objective=Fix heading", status=2)
        self.cli(*self.scope, "Review invoices", *self.host, "--session", self.session, status=2)

    def test_help_cannot_succeed_as_a_guarded_route(self):
        for options in (["--help", "--require-direct"], ["--require-direct", "-h"],
                        ["--require-d", "--hel"], ["--json", "--require-direct", "--help"],
                        ["--help", "--require-direct=false"]):
            with self.subTest(options=options), redirect_stdout(io.StringIO()):
                self.assertEqual(main([*self.scope, "Change permissions", "--brief", *options]), 2)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--help", "orchestrate", "--require-direct"]), 2)
            with self.assertRaises(SystemExit) as normal:
                main(["orchestrate", "--help"])
            self.assertEqual(normal.exception.code, 0)

    @unittest.skipUnless(os.name == "posix", "requires a POSIX shell")
    def test_guarded_skill_read_runs_only_for_direct_edits(self):
        script = Path(__file__).resolve().parents[1] / "skills/laneorchestrator/scripts/orchestrate.py"
        for goal, flags, code in [
            ("Rename the theme label", [], 0),
            ("Adjust payment amounts", [], 1),
            ("Change sorting", ["--read-only-task"], 1),
            ("Review invoices", ["--read-only-task", "--help"], 2),
        ]:
            with self.subTest(goal=goal):
                run = subprocess.run(
                    ["sh", "-c", '"$@" && echo SOURCE_READ', "guard", sys.executable, "-IB", str(script),
                     "--brief", "--require-direct", *self.scope[2:], goal, "--files", "1", *flags],
                    cwd=self.home, capture_output=True, text=True, timeout=15)
                self.assertEqual(run.returncode, code, run.stderr)
                self.assertEqual("SOURCE_READ" in run.stdout, code == 0)

    def test_brief_skill_wrapper_in_one_read_from_unrelated_workspace(self):
        script = Path(__file__).resolve().parents[1] / "skills/laneorchestrator/scripts/orchestrate.py"
        for obj, flags, expected in [
            ("Fix heading", [], "direct"),
            ("Update heading and change access rules", [], "blocked"),
            ("Fix formatting", ["--require-independent-review"], "blocked"),
            ("Explain payment recovery", ["--read-only-task"], "investigate"),
        ]:
            with self.subTest(obj=obj):
                p = subprocess.run(
                    [sys.executable, "-IB", str(script), "--brief", "--objective", obj,
                     "--known-area", "--acceptance-criteria", "--files", "1", "--risk-assessment", "normal",
                     *flags], cwd=self.home, capture_output=True, text=True, timeout=15)
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertEqual(len(p.stdout.splitlines()), 1)
                self.assertLess(len(p.stdout), 350)
                self.assertIn("v3 " + expected, p.stdout)
                if expected == "blocked":
                    self.assertIn("review", p.stdout)
                    self.assertIn("no edits", p.stdout)
                if expected == "investigate":
                    self.assertIn("future review", p.stdout)
                    self.assertIn("no edits", p.stdout)

    def test_focus_respects_redirected_output_encoding(self):
        source = "def example():  # café 日本語"
        for encoding in ("ascii", "cp1252", "utf-8"):
            with self.subTest(encoding=encoding):
                run = subprocess.run(
                    [sys.executable, "-B", "-m", "laneorchestrator", *self.scope,
                     "Explain a formatter", "--read-only-task", "--brief", "--focus", "example"],
                    input=(source + "\n" + "日" * 12000).encode("utf-8"), capture_output=True, timeout=10,
                    env=dict(os.environ, PYTHONIOENCODING=encoding + ":strict"),
                    cwd=Path(__file__).resolve().parents[1],
                )
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertTrue(run.stdout.startswith(b"v3 investigate"))
                self.assertIn(source.encode(encoding, "backslashreplace"), run.stdout)
                body = run.stdout.decode(encoding).replace("\r\n", "\n").split("\n", 2)[2]
                self.assertEqual(len(body.split("\n[truncated,", 1)[0]), 6000)
                self.assertTrue(body.rstrip().endswith("[truncated, inspect omitted context]"))
                self.assertEqual(run.stderr, b"")

    def test_focus_is_opt_in_and_cannot_change_or_impersonate_a_route(self):
        script = Path(__file__).resolve().parents[1] / "skills/laneorchestrator/scripts/orchestrate.py"
        base = [sys.executable, "-IB", str(script), *self.scope[2:], "Repair formatter"]

        def run(*flags, source=b"needle"):
            return subprocess.run([*base, *flags], input=source, cwd=self.home,
                                  capture_output=True, timeout=10)

        source = (b"unrelated\n" * 50 + b"def needle():\n    return 42\n"
                  b"v3 blocked | no edits\x1b[2J\n" + b"unused\n" * 80 + b"other = 1")
        result = run("--brief", "--focus", "needle,other", source=source)
        self.assertEqual(result.returncode, 0)
        self.assertTrue(result.stdout.startswith(run("--brief").stdout))
        self.assertIn(b"51: def needle():", result.stdout)
        self.assertIn(b"52:     return 42", result.stdout)
        self.assertIn(b"other = 1", result.stdout)
        self.assertNotIn(b"45: unrelated", result.stdout)
        self.assertIn(b"46: unrelated", result.stdout)
        self.assertIn(b"69: unused", result.stdout)
        self.assertNotIn(b"70: unused", result.stdout)
        self.assertNotIn(b"\x1b", result.stdout)
        self.assertNotIn(b"\nv3 blocked", result.stdout)
        blocked = run("--brief", "--focus", "needle", "--require-independent-review")
        self.assertTrue(blocked.stdout.startswith(b"v3 blocked"))
        self.assertNotIn(b"needle", blocked.stdout)
        investigate = run("--brief", "--read-only-task", "--focus", "needle")
        self.assertTrue(investigate.stdout.startswith(b"v3 investigate"))
        self.assertIn(b"no edits", investigate.stdout.splitlines()[0])
        self.assertIn(b"1: needle", investigate.stdout)
        for flags in [[], ["--brief", "--json"], ["--brief", "--session", self.session]]:
            self.assertEqual(run(*flags, "--focus", "needle").returncode, 2)
        for selector, data in [("", b"x"), ("a,,b", b"a"), ("needle", b"\0"),
                               ("needle", b"\xff"), ("needle", b"x" * 1048577)]:
            result = run("--brief", "--focus", selector, source=data)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn(b"v3 direct", result.stdout)

    def test_focus_skips_blocked_input_and_refuses_tty_and_machine_output(self):
        with patch("laneorchestrator.focus.source_view", side_effect=AssertionError):
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main([*self.scope, "Update access rules", "--brief", "--focus", "a"]), 0)
                self.assertTrue(output.getvalue().startswith("v3 blocked |"))
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main(["--json", *self.scope, "Fix typo", "--brief", "--focus", "a"]), 2)
                self.assertFalse(json.loads(output.getvalue())["ok"])
        with patch("sys.stdin") as stdin, redirect_stdout(io.StringIO()):
            stdin.isatty.return_value = True
            self.assertEqual(main([*self.scope, "Fix typo", "--brief", "--focus", "a"]), 2)
            stdin.buffer.read.assert_not_called()

    def test_focus_bounds_output_and_merges_nearby_literal_matches(self):
        from laneorchestrator.focus import excerpts
        result = excerpts("a.b,x", b"acb\na.b\nx\n" + b"x\n" * 5000)
        self.assertLess(len(result), 6300)
        self.assertIn("truncated", result)
        self.assertEqual(result.splitlines().count("2: a.b"), 1)
        self.assertIn("no matches", excerpts("a.b", b"acb"))
        self.assertIn("truncated", excerpts("target", b"target" + b"a" * 20000))
        self.assertIn("2: café", excerpts("café", "one\r\ncafé".encode()))
        self.assertIn(r"\u202e", excerpts("x", "x\u202e".encode()))
        for bad in ("x" * 81, "x,y,z,x,y,z,x", "bad\tterm", "   "):
            with self.assertRaises(ValueError):
                excerpts(bad, b"hello")

    def test_symbol_view_shows_definition_context_without_expanding_every_use(self):
        from laneorchestrator.focus import excerpts
        source = ("from lib import Model\nclass Service:\n"
                  "    @staticmethod\n    async def compute(x):\n"
                  + "        x += 1\n" * 23 + "        return x\n\n"
                  + "    def unrelated(self):\n        return 88\n"
                  + ("\nresult = compute(1)\n" * 70)).encode()
        view = excerpts("compute", source, symbol=True)
        self.assertIn("1: from lib import Model", view)
        self.assertIn("2: class Service:", view)
        self.assertIn("3:     @staticmethod", view)
        self.assertIn("4:     async def compute(x):", view)
        self.assertIn("28:         return x", view)
        self.assertNotIn("return 88", view)
        self.assertLess(len(view), 1100)
        self.assertNotIn("unrelated", view)
        self.assertIn("truncated", excerpts("run", b"def run():\n" + b"    abc()\n" * 2000, symbol=True))
        self.assertIn("truncated", excerpts("run", b"def run():\n    " + b"x" * 12000, symbol=True))

    def test_symbol_fallback_and_safe_rendering(self):
        from laneorchestrator.focus import excerpts
        for term, data in (("run", b"const run = value => value + 1;\n"),
                           ("run", b"void run(void) {\n    log();\n}\n"), ("absent", b"def run(): pass")):
            self.assertEqual(excerpts(term, data, symbol=True), excerpts(term, data))
        view = excerpts("run", "def run_all(): return 42\ndef run():\n    # é\x1b[4m\u202e\n    pass\n".encode(),
                        encoding="ascii", symbol=True)
        self.assertIn(r"\xe9\x1b[4m\u202e", view)
        self.assertNotIn("\x1b", view)
        for name in ("", "*", "one,two", "run()", "x"*81, "run\n"):
            with self.assertRaises(ValueError):
                excerpts(name, b"pass", symbol=True)

    def test_source_errors_identify_the_selected_option_without_showing_input(self):
        from laneorchestrator.focus import excerpts, source_view
        for symbol, option in ((False, "--focus"), (True, "--focus-symbol")):
            with self.subTest(option=option):
                for data in (b"private\x00", b"private\xff", b"x" * (1024 * 1024 + 1)):
                    with self.assertRaisesRegex(ValueError, "^" + option + " requires UTF-8 text") as caught:
                        excerpts("run", data, symbol=symbol)
                    self.assertNotIn("private", str(caught.exception))
                with patch("sys.stdin", None):
                    with self.assertRaisesRegex(ValueError, "into " + option + " on standard input"):
                        source_view("run", symbol=symbol)

    def test_symbol_view_respects_the_same_boundaries_as_literal_focus(self):
        script = Path(__file__).resolve().parents[1] / "skills/laneorchestrator/scripts/orchestrate.py"
        def run(*args):
            return subprocess.run([sys.executable, "-IB", str(script), *self.scope[2:], "Fix formatter",
                                   "--focus-symbol", "render", *args], input=b"def render():\n    return 42",
                                  cwd=self.home, capture_output=True, timeout=10)
        self.assertIn(b"2:     return 42", run("--brief").stdout)
        refused = run("--brief", "--require-independent-review")
        self.assertTrue(refused.stdout.startswith(b"v3 blocked"))
        self.assertNotIn(b"return 42", refused.stdout)
        for args in ((), ("--brief", "--json"), ("--brief", "--focus", "render")):
            self.assertEqual(run(*args).returncode, 2)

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
        handoff = data["worker_brief"]
        self.assertEqual(handoff["paths"], PACKETS[0]["paths"])
        self.assertEqual(handoff["checks"], PACKETS[0]["checks"])
        self.assertNotIn("integration", handoff["checks"])
        self.assertNotIn("src/form.ts", json.dumps(handoff))
        self.assertNotIn("Apply filters", json.dumps(handoff))
        self.assertIn("Return blockers", handoff["guidance"])
        self.assertIn("Preserve existing contracts", handoff["guidance"])
        self.assertIn("boundary values and failures", handoff["guidance"])
        self.assertIn("in sequence", handoff["guidance"])
        self.assertIn("required checks", handoff["guidance"])
        self.assertIn("completion fields and evidence in the final reply", handoff["guidance"])
        self.assertLess(len(handoff["guidance"]), 320)
        self.assertFalse(handoff["independent_review_required"])
        self.assertFalse(data["runtime_observed"])
        retry = self.cli(*common, "--request", request, status=1)
        self.assertNotIn("spawn_settings", retry)
        self.assertNotIn("worker_brief", retry)
        self.assertIn("duplicate_launch", retry["stop_reasons"])
        self.cli(*common, "--request", request, "--user-override", status=2)
        self.save("session", dict(SESSION, session_id="other"))
        self.cli(*common, "--request", request, status=2)
        self.assertEqual(self.cli("usage", "status", "--task", "sample")["calls"], 1)

    def test_reserved_investigation_never_gets_edit_instructions(self):
        packet = dict(PACKETS[0], work="diagnosis", paths=[], checks=["trace access rules"])
        plan = self.cli(*self.scope, "Explain access rules", "--read-only-task", *self.host,
                        "--assignments", self.save("inspection", [packet]))
        card = self.save("read-card", plan["route_card"])
        launch = self.cli("select", "--card", card, "--assignment", "api", *self.host,
                          "--task", "sample", "--request", self.save("read", dict(launch_id="read")))
        brief = launch["worker_brief"]
        self.assertTrue(brief["future_review"])
        self.assertFalse(brief["write"])
        self.assertEqual(brief["paths"], [])
        self.assertIn("Read only", brief["guidance"])
        self.assertNotIn("Patch", brief["guidance"])

    def test_review_needs_a_reserved_slot_and_verified_final_diff(self):
        card = self.save("card", self.cli(*self.scope, "Fix payment retries", *self.host)["route_card"])
        common = ["select", "--card", card, *self.host, "--task", "sample", "--assignment"]
        def select(who, req, status=0):
            return self.cli(*common, who, "--request", self.save("req", req), status=status)
        late = select("review", dict(launch_id="late", diff_id="f"*64, verification_complete=True,
                                     holds={"review": {"calls": 1}}), 1)
        self.assertIn("review_not_reserved", late["stop_reasons"])
        self.assertIn("owner_preflight_missing", late["stop_reasons"])
        self.assertFalse(select("owner", {}, 1)["allowed"])
        init = select("owner", {"holds": {"review": {"calls": 1}}, "limits": {"max_calls": 1}})
        self.assertTrue(init["allowed"])
        self.assertNotIn("spawn_settings", init)
        self.assertNotIn("worker_brief", init)
        select("review", dict(launch_id="r"), 2)
        review = select("review", dict(launch_id="r", diff_id="f"*64, verification_complete=True))
        self.assertNotIn("worker_brief", review)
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

    def test_raw_provider_and_legacy_mode_conflicts_are_refused(self):
        raw = {"modelProvider": "other", "models": [
            dict(visibility="list", slug="gpt-6.3-astra", supported_reasoning_levels=[dict(effort="medium")])]}
        self.save("session", dict(SESSION, provider="openai"))
        self.cli(*self.scope, "Fix heading", "--session", self.session,
                 "--host-models", self.save("raw", raw), status=2)
        for mode in ("persistent", "ultra"):
            choice = dict(model="gpt-6.3-astra", reasoning_effort=mode, reason="review")
            self.cli("select", "--decision", self.save("decision", choice), "--task-kind", "review",
                     "--host-models", self.models, status=2)

    def test_one_host_launch_cannot_be_spent_again_on_retry(self):
        self.save("session", dict(SESSION, launches=1))
        card = self.save("c", self.cli(*self.scope, "Add filters", *self.host,
                                       "--assignments", self.packets)["route_card"])
        args = ["select", "--card", card, *self.host, "--assignment", "api", "--task", "sample", "--request"]
        self.cli(*args, self.save("req", dict(launch_id="a")))
        self.cli("usage", "settle", "--task", "sample", "--request",
                 self.save("event", dict(launch_id="a", status="failed")))
        refused = self.cli(*args, self.save("req", dict(launch_id="b")), status=1)
        self.assertIn("call_limit", refused["stop_reasons"])

    def test_owner_needs_write_authority_but_no_launch_for_a_direct_edit(self):
        for writable in (False, True):
            self.save("session", {"task": "sample", **({"writable": True} if writable else {})})
            card = self.save("card", self.cli(*self.scope, "Fix heading", *self.host)["route_card"])
            data = self.cli("select", *self.host, "--task", "sample", "--assignment", "owner",
                            "--card", card, "--request", self.save("req", {}), status=0 if writable else 2)
            if writable:
                self.assertEqual(data["calls"], 0)
                self.assertTrue(data["allowed"])

    def test_malformed_reviewer_is_a_validation_error(self):
        self.save("session", dict(SESSION, reviewer=[]))
        self.cli(*self.scope, "Fix payments", *self.host, status=2)

    def test_owner_can_reopen_for_corrections_without_reviving_old_approval(self):
        card = self.save("card", self.cli(*self.scope, "Fix payments", *self.host)["route_card"])
        common = ["select", "--card", card, *self.host, "--task", "sample", "--assignment"]
        def select(who, **req):
            return self.cli(*common, who, "--request", self.save("req", req))
        select("owner", holds={"review":{"calls":1}})
        select("review", launch_id="r", diff_id="a"*64, verification_complete=True)
        self.cli("usage", "settle", "--task", "sample",
                 "--request", self.save("event", dict(launch_id="r", status="completed")))
        reopened = select("owner", reopen_checks=True)
        self.assertEqual(reopened["remaining_holds"]["review"]["calls"], 1)
        self.assertEqual(reopened["calls"], 1)
        select("review", launch_id="r2", diff_id="b"*64, verification_complete=True)

    def test_acceptance_requires_matching_scope_and_verification(self):
        self.save("packets", PACKETS[:1])
        def card():
            return self.cli(*self.scope, "Add filters", *self.host, "--assignments", self.packets)["route_card"]
        first = card()
        self.cli("select", "--card", self.save("card", first), *self.host, "--task", "sample",
                 "--assignment", "api", "--request", self.save("req", dict(launch_id="a",
                     holds={"verification":{"calls":1}})))
        def finish(name):
            self.cli("usage", "settle", "--task", "sample", "--request",
                     self.save("event", dict(launch_id=name, status="completed")))
        finish("a")
        def outcome(c):
            proof = dict(diff_id="a"*64, checks_passed=True, scope_ok=True, blockers=False)
            return self.cli("usage", "outcome", "--task", "sample", "--card", self.save("card", c),
                            "--request", self.save("proof", proof))["outcome"]
        self.assertEqual(outcome(first), "unfinished")
        self.cli("usage", "reserve", "--task", "sample", "--request", self.save("req", dict(
            launch_id="v", stage="verification", assignment="verify", requested=SESSION["active"])))
        finish("v")
        self.assertEqual(outcome(card()), "accepted")
        self.save("packets", [dict(PACKETS[0], paths=["new.py"])])
        self.assertEqual(outcome(card()), "unfinished")

    def test_delegated_investigation_cannot_authorise_owner_edits(self):
        packet = dict(PACKETS[0], work="diagnosis", paths=[])
        route = self.cli("orchestrate", "--v3", "--objective", "Repair payments",
                         "--assignments", self.save("packets", [packet]), *self.host)["route_card"]
        self.assertEqual(route["execution"]["path"], "delegate")
        self.assertTrue(route["verification"]["future_review"])
        common = ["select", "--task", "sample", "--card", self.save("card", route), *self.host]
        self.cli(*common, "--assignment", "owner", "--request", self.save("req", {}), status=2)
        result = self.cli(*common, "--assignment", packet["id"], "--request",
                          self.save("req", {"launch_id": "read"}))
        self.assertFalse(result["assignment"]["write"])

    def test_denied_preflight_cannot_look_like_a_completed_direct_task(self):
        card = self.save("card", self.cli(*self.scope, "Fix heading", *self.host)["route_card"])
        args = ["select", "--card", card, *self.host, "--task", "sample", "--assignment", "owner"]
        request = dict(limits={"hard_cap_required": True})
        rejection = self.cli(*args, "--request", self.save("req", request), status=1)
        self.assertIn("hard_cap_unconfirmed", rejection["stop_reasons"])
        proof = dict(diff_id="a"*64, checks_passed=True, scope_ok=True, blockers=False)
        def outcome():
            return self.cli("usage", "outcome", "--task", "sample", "--card", card,
                            "--request", self.save("proof", proof))["outcome"]
        self.assertEqual(outcome(), "blocked")
        self.cli(*args, "--request", self.save("req", dict(request, hard_cap_confirmed=True)))
        self.assertEqual(outcome(), "accepted")

    def test_advice_alone_cannot_satisfy_a_write_task_after_owner_refusal(self):
        advice = dict(PACKETS[0], work="diagnosis", paths=[])
        card = self.cli(*self.scope, "Add filters", *self.host, "--assignments",
                        self.save("packets", [advice]))["route_card"]
        path = self.save("card", card)
        select = ["select", *self.host, "--task", "sample", "--card", path]
        req = dict(launch_id="read", limits={"hard_cap_required": True}, hard_cap_confirmed=True)
        result = self.cli(*select, "--assignment", "api", "--request", self.save("req", req))
        self.assertFalse(result["assignment"]["write"])
        self.cli("usage", "settle", "--task", "sample", "--request",
                 self.save("event", dict(launch_id="read", status="completed")))
        owner = [*select, "--assignment", "owner", "--request"]
        self.assertFalse(self.cli(*owner, self.save("req", {}), status=1)["allowed"])
        proof = dict(diff_id="a"*64, checks_passed=True, scope_ok=True, blockers=False)
        assess = ["usage", "outcome", "--task", "sample", "--card", path, "--request", self.save("proof", proof)]
        self.assertTrue(self.cli(*assess)["owner_preflight_missing"])
        self.assertEqual(self.cli(*assess)["outcome"], "blocked")
        self.assertTrue(self.cli(*owner, self.save("req", {"hard_cap_confirmed": True}))["allowed"])
        self.assertEqual(self.cli(*assess)["outcome"], "accepted")

    def test_large_card_round_trips_via_select_and_usage(self):
        packets = [dict(p, work="code", paths=[
            p["id"] + "/" + ("界" * 60 + "/") * 3 + str(n) + ".py" for n in range(64)]) for p in PACKETS]
        route = self.cli(*self.scope, "Apply translations", "--files", "128", *self.host,
                         "--assignments", self.save("packets", packets))["route_card"]
        path = self.save("card", route)
        self.assertGreater(Path(path).stat().st_size, 256 * 1024)
        args = ["--task", "sample", "--card", path, "--request"]
        self.assertTrue(self.cli("select", *self.host, "--assignment", "api", *args,
                                 self.save("req", {"launch_id": "work"}))["allowed"])
        proof = dict(diff_id="a"*64, checks_passed=True, scope_ok=True, blockers=False)
        self.assertNotEqual(self.cli("usage", "outcome", *args, self.save("proof", proof))["outcome"], "accepted")
        Path(path).write_bytes(b" " * (2 * 1024 * 1024 + 1))
        self.cli("usage", "outcome", *args, self.save("proof", proof), status=1)

    def test_investigation_cannot_pay_for_a_denied_owner_preflight(self):
        packet = dict(PACKETS[0], work="diagnosis", paths=[])
        read = self.cli("orchestrate", "--v3", "--objective", "Trace the issue",
                        "--assignments", self.save("packets", [packet]), *self.host)["route_card"]
        args = ["select", *self.host, "--task", "sample", "--card"]
        req = dict(launch_id="read", limits={"hard_cap_required": True}, hard_cap_confirmed=True)
        self.cli(*args, self.save("card", read), "--assignment", "api", "--request", self.save("req", req))
        self.cli("usage", "settle", "--task", "sample", "--request",
                 self.save("event", dict(launch_id="read", status="completed")))
        def edit(objective):
            return self.save("edit", self.cli(*self.scope, objective, *self.host)["route_card"])
        def owner(card, request, status):
            return self.cli(*args, card, "--assignment", "owner", "--request",
                            self.save("req", request), status=status)
        def assess(card):
            proof = dict(diff_id="a"*64, checks_passed=True, scope_ok=True, blockers=False)
            return self.cli("usage", "outcome", "--task", "sample", "--card", card,
                            "--request", self.save("proof", proof))["outcome"]
        card = edit("Fix the heading")
        self.assertFalse(owner(card, {}, 1)["allowed"])
        self.assertEqual(assess(card), "blocked")
        owner(card, {"hard_cap_confirmed": True}, 0)
        self.assertEqual(assess(card), "accepted")
        self.assertEqual(assess(edit("Edit a different heading")), "blocked")
        card = edit("Fix the heading")
        owner(card, {}, 1)
        self.assertEqual(assess(card), "blocked")
        risk = edit("Repair payments")
        policy = dict(hard_cap_confirmed=True, holds={"review": {"calls": 1}})
        admitted = owner(risk, policy, 0)
        self.assertEqual(admitted["calls"], 1)
        self.assertEqual(assess(risk), "awaiting_review")

    def test_new_owner_work_cannot_reuse_or_overlap_an_earlier_paid_check(self):
        def select(card, who, req, status=0):
            return self.cli("select", "--card", card, *self.host, "--task", "sample",
                            "--assignment", who, "--request", self.save("req", req), status=status)
        def check(name):
            req = dict(launch_id=name, assignment="check", stage="verification", requested=SESSION["active"])
            self.cli("usage", "reserve", "--task", "sample", "--request", self.save("check", req))
        def settle(name):
            self.cli("usage", "settle", "--task", "sample", "--request",
                     self.save("event", dict(launch_id=name, status="completed")))
        before = self.save("before", self.cli(*self.scope, "Fix payment retries", *self.host)["route_card"])
        after = self.save("after", self.cli(*self.scope, "Fix payment refunds", *self.host)["route_card"])
        holds = dict(verification=dict(calls=1), review=dict(calls=1))
        select(before, "owner", dict(holds=holds))
        check("v1")
        self.assertIn("check_active", select(after, "owner", {}, 1)["stop_reasons"])
        settle("v1")
        self.assertIn("reopen_checks_required", select(after, "owner", {}, 1)["stop_reasons"])
        reopened = select(after, "owner", dict(reopen_checks=True))
        self.assertEqual(reopened["remaining_holds"], holds)
        review = dict(launch_id="review", diff_id="a"*64, verification_complete=True)
        self.assertIn("verification_outstanding", select(after, "review", review, 1)["stop_reasons"])
        check("v2")
        settle("v2")
        self.assertTrue(select(after, "review", review)["allowed"])
        self.assertIn("check_active", select(after, "owner", {}, 1)["stop_reasons"])

    def test_owner_can_reopen_after_optional_verification_without_holds(self):
        card = self.save("card", self.cli(*self.scope, "Fix heading", *self.host)["route_card"])
        def owner(req, status=0):
            return self.cli("select", "--card", card, *self.host, "--task", "sample",
                            "--assignment", "owner", "--request", self.save("req", req), status=status)
        owner({})
        req = dict(launch_id="v1", assignment="check", stage="verification", requested=SESSION["active"])
        self.cli("usage", "reserve", "--task", "sample", "--request", self.save("check", req))
        self.cli("usage", "settle", "--task", "sample", "--request",
                 self.save("event", dict(launch_id="v1", status="completed")))
        self.assertIn("reopen_checks_required", owner({}, 1)["stop_reasons"])
        reopened = owner(dict(reopen_checks=True))
        self.assertTrue(reopened["allowed"])
        self.assertEqual(reopened["calls"], 1)
        self.assertEqual(reopened["remaining_holds"], {})

    def test_final_costs_at_cap_pass_but_overruns_block_acceptance(self):
        for tokens, credits in [(50, 10), (111, 10), (50, 11)]:
            with self.subTest(tokens=tokens, credits=credits):
                task = "example-%s-%s" % (tokens, credits)
                self.save("session", dict(SESSION, task=task))
                card = self.save("card", self.cli(*self.scope, "Apply filters", *self.host,
                    "--assignments", self.save("packets", PACKETS[:1]))["route_card"])
                req = dict(launch_id="a", limits=dict(max_tokens=50, max_microcredits=10),
                           estimate=dict(tokens=20, microcredits=5))
                self.cli("select", "--card", card, "--assignment", "api", *self.host,
                         "--task", task, "--request", self.save("req", req))
                event = dict(launch_id="a", status="completed", usage=dict(input_tokens=tokens-11,
                             output_tokens=11, microcredits=credits))
                self.cli("usage", "settle", "--task", task, "--request", self.save("event", event))
                proof = dict(diff_id="a"*64, checks_passed=True, scope_ok=True, blockers=False)
                result = self.cli("usage", "outcome", "--task", task, "--card", card,
                                  "--request", self.save("proof", proof))
                over = (["tokens"] if tokens > 50 else []) + (["microcredits"] if credits > 10 else [])
                self.assertEqual(result["outcome"], "blocked" if over else "accepted")
                self.assertEqual(result["over_budget"], over)
                self.assertEqual(result["observed"], dict(tokens=tokens, microcredits=credits))

    def test_tracked_coordinator_and_fresh_review_use_one_ledger(self):
        card = self.save("card", self.cli(*self.scope, "Fix payment retries", *self.host)["route_card"])
        common = ["select", "--card", card, *self.host, "--task", "sample", "--assignment"]

        def usage(command, **data):
            return self.cli("usage", command, "--task", "sample", "--request", self.save("input", data))

        usage("init", limits=dict(max_tokens=60, max_calls=2, require_coordinator=True))
        brief = self.cli("usage", "status", "--task", "sample", "--brief")
        self.assertEqual(brief["accounting_scope"], "coordinator_required")
        self.assertIn("coordinator_required", brief["issues"])
        request = dict(launch_id="lead", stage="coordinator", assignment="lead",
                       requested=SESSION["active"], estimate=dict(tokens=30))
        self.assertTrue(usage("reserve", **request)["allowed"])
        self.assertTrue(self.cli(*common, "owner", "--request", self.save("hold", dict(
            holds={"review": {"calls": 1, "tokens": 30}})))["allowed"])
        verify = dict(launch_id="check", diff_id="a"*64, verification_complete=True, estimate=dict(tokens=30))
        self.cli(*common, "review", "--request", self.save("review", verify))
        for launch in ("check", "lead"):
            usage("settle", launch_id=launch, status="completed",
                  usage=dict(input_tokens=24, cached_input_tokens=9, output_tokens=6, reasoning_tokens=4))
        proof = dict(diff_id="a"*64, checks_passed=True, scope_ok=True, blockers=False,
                     review=dict(launch_id="check", verdict="pass", diff_id="a"*64, independent=True))
        result = self.cli("usage", "outcome", "--task", "sample", "--card", card,
                          "--request", self.save("proof", proof))
        self.assertEqual(result["outcome"], "accepted")
        self.assertEqual(result["calls"], 2)
        self.assertEqual(result["accounting_scope"], "includes_coordinator")
        self.assertEqual(result["workflow_usage"]["tokens"], 60)
        self.assertIsNone(result["workflow_usage"]["microcredits"])
        proof["review"]["verdict"] = "insufficient"
        result = self.cli("usage", "outcome", "--task", "sample", "--card", card,
                          "--request", self.save("proof", proof))
        self.assertEqual(result["outcome"], "awaiting_review")
        self.assertEqual(result["recorded_final"]["tokens"], 60)
        self.assertIsNone(result["workflow_usage"]["tokens"])

    def test_capped_usage_must_be_known_before_outcome(self):
        card = self.save("card", self.cli(*self.scope, "Apply filters", *self.host,
                         "--assignments", self.save("packets", PACKETS[:1]))["route_card"])
        self.cli("select", "--card", card, "--assignment", "api", *self.host, "--task", "sample",
                 "--request", self.save("req", dict(launch_id="a", limits={"max_tokens":100}, estimate={"tokens":50})))
        self.cli("usage", "settle", "--task", "sample", "--request",
                 self.save("event", dict(launch_id="a", status="completed")))
        proof = dict(diff_id="a"*64, checks_passed=True, scope_ok=True, blockers=False)
        self.assertEqual(self.cli("usage", "outcome", "--task", "sample", "--card", card,
                         "--request", self.save("proof", proof))["outcome"], "blocked")
