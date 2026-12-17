"""Reconcile the public, anonymised measurements without model access."""
import csv
import json
import unittest
from collections import Counter, defaultdict
from contextlib import ExitStack
from pathlib import Path

from scripts.paired_evidence import analyse

REPORT = Path(__file__).resolve().parents[1] / "reports" / "v0.6.0"


def read_csv(path):
    with (REPORT / path).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class PublishedEvidenceTests(unittest.TestCase):
    def test_frozen_pairs_replay_with_declared_gaps(self):
        files = sorted((REPORT / "snapshots").glob("*.csv"))
        self.assertEqual(17, len(files))
        with ExitStack() as stack:
            streams = [stack.enter_context(f.open(encoding="utf-8", newline="")) for f in files]
            report = analyse(streams[0], draws=0, additional=streams[1:], strict=True)
        a = report["accounting"]
        self.assertEqual(48, a["reused_references"])
        self.assertEqual(0, a["unique_external_controls"])
        self.assertEqual(2, a["unconfirmed_usage"])
        self.assertIsNone(a["totals"]["tokens"])
        rows = [r for f in files for r in read_csv(f)]
        self.assertEqual(len(rows) - 48, a["unique_calls"])
        self.assertEqual(Counter({"timeout": 2}), Counter(
            r["call_status"] for r in rows if r["call_status"] != "completed"))
        first = [r for r in rows if r["role"] == "build" and r["attempt"] == "first"]
        self.assertEqual(Counter({"native": 1220, "lane": 1220}), Counter(r["arm"] for r in first))
        catalog = read_csv("sources.csv")
        self.assertEqual(1101, len(catalog))
        self.assertEqual({(x["task"], x["family"]) for x in catalog},
                         {(r["task"], r["family"]) for r in first})
        self.assertEqual(1101, len({x["task"] for x in first}))

    def test_engineering_starters_match_the_published_objectives(self):
        starters = json.loads((REPORT / "starters.json").read_text(encoding="utf-8"))
        self.assertEqual(128, len(starters))
        objectives = read_csv("engineering.csv")
        self.assertEqual({r["task"] for r in objectives}, set(starters))
        for r in objectives:
            starter = starters[r["task"]]
            self.assertEqual(r["objective"], starter["objective"])
            self.assertEqual(r["scope"], f"{len(starter['allowed'])} of {len(starter['files'])}")
            self.assertTrue(starter["allowed"])
            for path in list(starter["files"]) + starter["allowed"]:
                self.assertFalse(Path(path).is_absolute())
                self.assertNotIn("..", Path(path).parts)

    def test_evalplus_distinguishes_base_and_combined_grades(self):
        rows = read_csv("evalplus.csv")
        self.assertEqual(1084, len(rows))
        for arm, base, combined in (("native", 536, 486), ("lane", 538, 488)):
            selected = [r for r in rows if r["arm"] == arm]
            self.assertEqual(542, len({(r["family"], r["id"]) for r in selected}))
            self.assertEqual(base, sum(r["base_passed"] == "True" for r in selected))
            self.assertEqual(combined, sum(r["combined_passed"] == "True" for r in selected))

    def test_interactive_counters_and_team_boundaries(self):
        for filename, count in (("complete-sanitized", 67), ("parallel-actors", 16),
                                ("direct-g", 12), ("direct-h", 12)):
            rows = read_csv(f"interactive/{filename}.csv")
            self.assertEqual(count, len(rows))
            for row in rows:
                self.assertEqual(int(row["total_tokens"]), int(row["input_tokens"]) + int(row["output_tokens"]))
                self.assertLessEqual(int(row["cached_input_tokens"]), int(row["input_tokens"]))
                self.assertLessEqual(int(row["reasoning_tokens"]), int(row["output_tokens"]))
        parallel = defaultdict(int)
        for row in read_csv("interactive/parallel-actors.csv"):
            parallel[row["case"], row["arm"]] += int(row["total_tokens"])
        self.assertEqual(parallel, {(r["case"], r["arm"]): int(r["total_tokens"])
                                    for r in read_csv("interactive/parallel-arms.csv")})
        for r in read_csv("interactive/release-g-economy.csv"):
            self.assertEqual(int(r["team_total"]), int(r["parent_total"]) + int(r["child_total"]))

    def test_direct_h_confirmation_matches_the_summary(self):
        for arm, total, cached, seconds in (("native", 238171, 180897, 209.82970),
                                           ("lane", 246481, 212798, 229.44055)):
            rows = [r for r in read_csv("interactive/direct-h.csv") if r["arm"] == arm]
            self.assertEqual(6, len({r["case"] for r in rows}))
            self.assertEqual(3, sum(r["order"] == "1" for r in rows))
            self.assertEqual(total, sum(int(r["total_tokens"]) for r in rows))
            self.assertEqual(cached, sum(int(r["cached_input_tokens"]) for r in rows))
            self.assertAlmostEqual(seconds, sum(float(r["process_seconds"]) for r in rows), places=3)
            for r in rows:
                self.assertEqual(("True", "True", "False"), (r["functional"], r["strict"], r["partial"]))
                self.assertEqual(int(arm == "lane"), int(r["route_attempts"]))

    def test_delegation_totals_include_both_actors_and_do_not_add_worker_wait_time(self):
        for cohort, arm, tokens, seconds, accepted in (
            ("h", "Native locked", 1325513, 453.77935, 8), ("h", "Lane Economy", 1439506, 432.14285, 7),
            ("i", "Native locked", 1346353, 483.85634, 8), ("i", "Lane Economy", 1349706, 447.68196, 8),
        ):
            rows = [r for r in read_csv(f"interactive/release-{cohort}-economy.csv") if r["arm"] == arm]
            self.assertEqual(8, len({r["case"] for r in rows}))
            self.assertEqual(8, sum(r["functional"] == "True" for r in rows))
            self.assertEqual(accepted, sum(r["strict"] == "True" for r in rows))
            self.assertEqual(tokens, sum(int(r["team_total_tokens"]) for r in rows))
            self.assertAlmostEqual(seconds, sum(float(r["team_process_seconds"]) for r in rows), places=4)
            for row in rows:
                for kind in ("parent", "child"):
                    self.assertEqual(int(row[kind + "_total_tokens"]),
                                     int(row[kind + "_input_tokens"]) + int(row[kind + "_output_tokens"]))
                    self.assertLessEqual(int(row[kind + "_cached_input_tokens"]), int(row[kind + "_input_tokens"]))
                    self.assertLessEqual(int(row[kind + "_reasoning_tokens"]), int(row[kind + "_output_tokens"]))
                for key in ("total_tokens", "cached_input_tokens", "standard_equivalent"):
                    self.assertAlmostEqual(float(row["team_" + key]), float(row["parent_" + key])
                                           + float(row["child_" + key]), places=4)
                self.assertLessEqual(float(row["child_seconds_within_parent"]), float(row["team_process_seconds"]))

    def test_final_confirmation_uses_all_turns_and_keeps_cached_input_separate(self):
        actors = read_csv("interactive/validation-n-actors.csv")
        totals = read_csv("interactive/validation-n-arms.csv")
        self.assertEqual(["lane", "native"], sorted(r["arm"] for r in totals))
        for total in totals:
            rows = [r for r in actors if r["arm"] == total["arm"]]
            self.assertEqual(8, len(rows))
            for field in ("strict", "functional"):
                self.assertEqual(8, sum(r[field] == "True" for r in rows))
                self.assertEqual("8", total[field])
            for field in ("total_tokens", "input_tokens", "cached_input_tokens", "output_tokens", "reasoning_tokens"):
                self.assertEqual(int(total[field]), sum(int(r[field]) for r in rows))
            uncached = int(total["input_tokens"]) - int(total["cached_input_tokens"])
            estimate = (200 * uncached + 10 * int(total["cached_input_tokens"]) + 1000 * int(total["output_tokens"])) / 1e6
            self.assertAlmostEqual(estimate, float(total["standard_equivalent"]))

    def test_interactive_pairs_reconcile_with_reported_counters(self):
        for prefix in ("release-i", "context-i", "validation-k", "validation-l", "validation-m", "validation-n"):
            study = json.loads((REPORT / "interactive" / f"{prefix}-safe.json").read_text(encoding="utf-8"))
            pairs = read_csv(f"interactive/{prefix}-safe.csv")
            count = study["pairs"]
            self.assertEqual(count, len(pairs))
            self.assertEqual(count, len({r["task"] for r in pairs}))
            actors = read_csv(f"interactive/{prefix}-actors.csv")
            self.assertEqual(2 * count, len(actors))
            for task in pairs:
                runs = [r for r in actors if r["task"] == task["task"]]
                self.assertEqual(Counter({"native": 1, "lane": 1}), Counter(r["arm"] for r in runs))
                self.assertEqual(1, len({r["starter_tree"] for r in runs}))
                for r in runs:
                    self.assertEqual(task["first"], r["first"])
                    self.assertRegex(r["patch_sha256"], "^[a-f0-9]{64}$")
                    self.assertEqual(("gpt-6.3-astra", "high"), (r["accepted_model"], r["accepted_effort"]))
                    expected = int(task["lane_invocations"]) if r["arm"] == "lane" else 0
                    self.assertEqual(expected, int(r["routes"]))
                    if r["arm"] == "lane" and (prefix != "validation-l" or r["strict"] == "True"):
                        self.assertEqual(expected, 1)
                    self.assertEqual(int(r["total_tokens"]), int(r["input_tokens"]) + int(r["output_tokens"]))
                    self.assertLessEqual(int(r["cached_input_tokens"]), int(r["input_tokens"]))
                    self.assertLessEqual(int(r["reasoning_tokens"]), int(r["output_tokens"]))
                    self.assertEqual(task[r["arm"] + "_functional"], r["functional"])
                    self.assertEqual(task[r["arm"] + "_workflow"], r["strict"])
            self.assertFalse(study["actual_charges_available"])
            for arm in ("native", "lane"):
                totals = study["totals"][arm]
                self.assertEqual(count // 2, sum(r["first"] == arm for r in pairs))
                for metric in ("input_tokens", "output_tokens", "reasoning_tokens", "cached_input_tokens",
                               "total_tokens", "commands", "turn_seconds", "process_seconds", "standard_equivalent"):
                    self.assertAlmostEqual(totals[metric], sum(float(r[metric]) for r in actors
                                                              if r["arm"] == arm), places=4)
                self.assertEqual(totals["strict"], sum(r[arm + "_workflow"] == "True" for r in pairs))
                self.assertEqual(totals["functional"], sum(r[arm + "_functional"] == "True" for r in pairs))
                self.assertEqual(totals["total_tokens"], totals["input_tokens"] + totals["output_tokens"])
                cached = totals["cached_input_tokens"]
                cost = 200 * (totals["input_tokens"] - cached) + 10 * cached + 1000 * totals["output_tokens"]
                self.assertAlmostEqual(cost / 1_000_000, totals["standard_equivalent"])
                for key in ("standard_equivalent", "process_seconds"):
                    self.assertAlmostEqual(totals[key], sum(float(r[arm + "_" + key]) for r in pairs), places=4)

    def test_failed_workflow_keeps_all_commands_and_costs(self):
        events = read_csv("interactive/validation-l-routes.csv")
        actors = read_csv("interactive/validation-l-actors.csv")
        self.assertEqual(len(events), 8)
        self.assertEqual(len({r["task"] for r in events}), len(events))
        self.assertEqual(sum(int(r["lane_router_commands"]) for r in events), 11)
        self.assertEqual(sum(len({r["patch_sha256"] for r in actors if r["case"] == case}) == 1
                             for case in {r["case"] for r in actors}), 4)
        self.assertEqual(sum(int(r["lane_route_responses"]) for r in events), 10)
        self.assertEqual(sum(int(r["lane_help_calls"]) for r in events), 1)
        failures = [r for r in events if r["lane_workflow"] != "True"]
        self.assertEqual([r["lane_command_sequence"] for r in failures],
                         ["blocked then help then investigate then direct"])
        for event in events:
            run, = (r for r in actors if r["arm"] == "lane" and r["task"] == event["task"])
            self.assertEqual(run["strict"], event["lane_workflow"])
            self.assertEqual(run["nonzero_commands"], event["lane_shell_nonzero"])
            self.assertEqual(run["routes"], event["lane_router_commands"])
            self.assertEqual(run["case"] == "L07", event["lane_workflow"] == "False")
            self.assertEqual(int(run["routes"]),
                             int(event["lane_route_responses"]) + int(event["lane_help_calls"]))
        summary = json.loads((REPORT / "interactive/validation-l-safe.json").read_text(encoding="utf-8"))
        for arm, passes in (("native", 8), ("lane", 7)):
            totals = summary["totals"][arm]
            self.assertAlmostEqual(totals["tokens_per_strict_pass"], totals["total_tokens"] / passes)

    def test_per_pass_totals_include_failures_and_na_is_preserved(self):
        from scripts.interactive_outcomes import compare, replay
        reports = replay()
        m = reports["validation-m-actors"]
        self.assertEqual((m["native"]["verified"], m["lane"]["verified"]), (8, 6))
        self.assertEqual(m["lane"]["functional"], 7)
        self.assertEqual(m["lane"]["total_tokens"]["per_verified"], 258242 / 6)
        self.assertEqual(m["total_tokens_change_pct"]["lower"], 8)
        self.assertAlmostEqual(m["total_tokens_change_pct"]["per_verified"], 0.77, places=2)
        self.assertAlmostEqual(m["standard_equivalent_change_pct"]["per_verified"], 29.62, places=2)
        self.assertAlmostEqual(m["process_seconds_change_pct"]["per_verified"], 25.30, places=2)
        self.assertAlmostEqual(reports["release-i-economy"]["lane"]["standard_equivalent"]["total"],
                               49.6559, places=4)
        sample = read_csv("interactive/validation-m-actors.csv")[:2]
        for broken in ([], sample[:1], sample + sample, [dict(sample[0], total_tokens="nan"), sample[1]]):
            with self.assertRaises(ValueError):
                compare(broken)
        sample[0]["total_tokens"] = ""
        partial = compare(sample)
        self.assertIsNone(partial["native"]["total_tokens"]["total"])
        self.assertIsNone(partial["total_tokens_change_pct"]["total"])
        self.assertIsNone(partial["lane"]["standard_equivalent"]["per_verified"])
        self.assertEqual(partial["total_tokens_change_pct"]["missing"], 1)

    def test_guarded_outcomes_retain_refusals_and_unsuccessful_commands(self):
        rows = read_csv("interactive/validation-m-routing.csv")
        self.assertEqual(len(rows), 16)
        self.assertEqual(len({(r["task"], r["arm"]) for r in rows}), 16)
        for r in rows:
            self.assertEqual(int(r["arm"] == "lane"), int(r["require_direct_requests"]))
            self.assertEqual(r["objective_changes_after_block"], "0")
            self.assertEqual(r["help_commands"], "0")
        self.assertEqual(sum(int(r["blocked"]) for r in rows), 1)
        self.assertEqual(sum(int(r["direct"]) for r in rows), 7)
        self.assertEqual(Counter((r["sequence"], r["functional"]) for r in rows if r["workflow"] == "False"),
                         Counter({("direct", "True"): 1, ("blocked", "False"): 1}))


class ProjectReceiptTests(unittest.TestCase):
    def test_shell_diagnostic_reconciles_exact_credit_totals(self):
        from decimal import Decimal
        from scripts.interactive_outcomes import PROJECTS
        table = PROJECTS.read_text(encoding="utf-8").split("### Shell portability check", 1)[1]
        lines = [line for line in table.splitlines() if line.startswith(("| W0", "| All |"))]
        self.assertEqual(len(lines), 10)
        rows = [[s.strip().replace(",", "") for s in line.strip("|").split("|")] for line in lines]
        for arm in ("P", "B"):
            cases = [row for row in rows if row[1] == arm and row[0] != "All"]
            self.assertEqual([row[0] for row in cases], ["W01", "W02", "W03", "W04"])
            total, = [row for row in rows if row[:2] == ["All", arm]]
            for col in (2, 3, 4, 5, 8, 9):
                self.assertEqual(int(total[col]), sum(int(row[col]) for row in cases))
            for row in cases + [total]:
                inputs, cached, output, tokens = map(int, row[2:6])
                self.assertEqual(tokens, inputs + output)
                self.assertTrue(0 <= cached <= inputs)
                estimate = Decimal(200 * (inputs - cached) + 10 * cached + 1000 * output) / 1_000_000
                self.assertEqual(Decimal(row[6]), estimate if row == total else round(estimate, 4))

    def test_first_submission_scope_cache_and_per_pass_denominator(self):
        from scripts.interactive_outcomes import PROJECTS, project_records, replay_projects
        text = PROJECTS.read_text(encoding="utf-8")
        records = project_records(text)
        self.assertEqual(176, sum(map(len, records.values())))
        self.assertEqual(set(records["X01"]), set("NPB"))
        self.assertEqual({r["B"]["order"] for k, r in records.items() if k.startswith("X")},
                         {"NPB", "BNP", "BPN", "PNB", "NBP", "PBN"})
        self.assertEqual(0, records["S05"]["S"]["strict"])
        self.assertEqual(19950, records["S05"]["S"]["total_tokens"])
        self.assertAlmostEqual(2.4705, records["S05"]["S"]["standard_equivalent"])
        self.assertEqual(0, records["S05"]["S"]["first"])
        replay = replay_projects(text, draws=100)
        self.assertEqual(replay["S"]["SN"]["S"]["verified"], 11)
        self.assertAlmostEqual(replay["S"]["SN"]["S"]["total_tokens"]["per_verified"], 426075 / 11)
        self.assertAlmostEqual(replay["T"]["SN"]["standard_equivalent_change_pct"]["per_verified"],
                               20.37, places=2)
        self.assertEqual(replay["T"]["AP"]["total_tokens_change_pct"]["lower"], 8)
        self.assertEqual(replay["J"]["AP"]["pairs"], 8)
        self.assertEqual(replay["T"]["AL"]["L"], replay["T"]["LP"]["L"])
        self.assertEqual(replay["J"]["PN"]["P"], replay["J"]["AP"]["P"])
        self.assertNotIn("native", replay["T"]["AL"])
        self.assertEqual(set(replay["X"]), {"BP", "BN", "PN"})
        self.assertEqual(replay["X"]["BP"]["pairs"], 12)
        self.assertEqual(replay["X"]["BN"]["B"], replay["X"]["BP"]["B"])
        self.assertEqual(replay["T"]["AP"]["total_tokens_change_pct"]["defined_draws"], 100)

    def test_corrupt_project_rows_fail_closed(self):
        from scripts.interactive_outcomes import PROJECTS, project_records
        text = PROJECTS.read_text(encoding="utf-8")
        line = next(s for s in text.splitlines() if s.startswith("S05,") and ",S,AH," in s)
        for wrong in ("", line + "\n" + line, line.replace(",AH,", ",TM,"),
                      line.replace(",0,0,", ",0,1,"), line.replace(",9610,", ",9999999,"),
                      line.replace(",9610,", ",,"), line.replace(",9610,", ",-2,"),
                      line.replace("NSAPL", "NNAPL"), line.replace(",383,96,", ",383,384,")):
            with self.subTest(value=wrong), self.assertRaises(ValueError):
                project_records(text.replace(line, wrong, 1))
        for part, replacement in (("X01,NPB", "X01,BPN"), ("X01,NPB,1,B,TM", "X01,NPB,1,B,AH"),
                                  ("X07,NPB,2,B,AH", "X07,NPB,2,B,TM")):
            with self.subTest(field=part), self.assertRaises(ValueError):
                project_records(text.replace(part, replacement))


class Release063Tests(unittest.TestCase):
    """Check the frozen paired results without reading any private evidence."""
    root = REPORT.parent / "v0.6.3"

    def test_project_grades_and_exclusive_counters(self):
        from decimal import Decimal
        import hashlib

        studies = {
            "installed": ("6ba62649781e346508bb699cd9a8ce3d13688c84bfd00dad7be963b091c5a366", 8,
                          {"N": (562284, "21.660390", "288.011187"), "S": (380451, "21.409450", "270.210064"),
                           "T": (416580, "2.31960375", "235.847620"), "L": (375497, "2.399025", "225.354828")}),
            "editor": ("c568ba68bb1ee6fe1bf41e87a6f523300f39c4a1de33ba1934173875b1723ba9", 12,
                       {"N": (831408, "35.442400", "447.658689"), "P": (803825, "31.172040", "442.850633"),
                        "B": (386733, "15.39981875", "371.650647")}),
        }
        for study, (checksum, count, expected) in studies.items():
            path = self.root / (study + ".csv")
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), checksum)
            with path.open(encoding="ascii", newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(Counter(r["arm"] for r in rows), {arm: count for arm in expected})
            self.assertEqual(len(set(r["fixture_sha256"] for r in rows)), count)
            self.assertEqual(len(set((r["project"], r["arm"]) for r in rows)), len(rows))
            for arm, (total, costs, seconds) in expected.items():
                amounts = [0, Decimal(0), Decimal(0)]
                for row in (r for r in rows if r["arm"] == arm):
                    for flag in ("issued", "functional", "strict", "usage_final"):
                        self.assertEqual(row[flag], "true" if study == "installed" else "1")
                    self.assertEqual(row["runtime"], "unknown")
                    model = row.get("model") or row["accepted_model"]
                    self.assertIn(model, ("gpt-6.3-astra", "gpt-6.1-terra"))
                    inputs, cached, outputs = (int(row[k]) for k in (
                        "input_tokens", "cached_input_tokens", "output_tokens"))
                    self.assertTrue(0 <= cached <= inputs and 0 <= int(row["reasoning_tokens"]) <= outputs)
                    self.assertEqual(inputs + outputs, int(row["total_tokens"]))
                    base = 200 if model == "gpt-6.3-astra" else 25
                    credits = Decimal((20 * (inputs - cached) + cached + 100 * outputs) * base) / 20_000_000
                    self.assertEqual(credits, Decimal(row.get("estimated_credits") or row["standard_credits"]))
                    amounts[0] += inputs + outputs
                    amounts[1] += credits
                    amounts[2] += Decimal(row["process_seconds"])
                self.assertEqual(amounts, [total, Decimal(costs), Decimal(seconds)])

    def test_public_controller_comparison_replays_in_an_isolated_interpreter(self):
        import subprocess
        import sys

        result = subprocess.run([sys.executable, "-IB", str(self.root / "livecodebench" / "verify.py")],
                                capture_output=True, text=True, timeout=90)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("188 scheduled rows", result.stdout)
