"""Replay the five public study tables without private inputs or model calls."""
import csv
import unittest
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path


REPORT = Path(__file__).resolve().parents[1] / "reports" / "v0.6.2"
STUDIES = {"Y": (8, "NSTL"), "F": (8, "NSPB"), "E": (8, "NL"), "R": (6, "NPL"), "V": (4, "NL")}
METRICS = ("total_tokens", "estimated_credits", "elapsed_seconds")


def total(rows, field):
    return sum(Decimal(row[field]) for row in rows)


def strict(rows):
    return sum(row["strict"] == "1" and row["final"] == "1" for row in rows)


def change(trial, control, field):
    return 100 * (total(trial, field) * strict(control) / (total(control, field) * strict(trial)) - 1)


class ReleaseEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (REPORT / "attempts.csv").open(encoding="utf-8", newline="") as stream:
            cls.rows = list(csv.DictReader(stream))
        cls.arms = defaultdict(list)
        for row in cls.rows:
            cls.arms[row["study"] + row["arm"]].append(row)
        cls.report = (REPORT / "README.md").read_text(encoding="utf-8")

    def test_paired_projects_and_submission_grades(self):
        self.assertEqual(Counter(row["study"] for row in self.rows), {"Y": 32, "F": 32, "E": 16, "R": 18, "V": 12})
        for study, (size, arms) in STUDIES.items():
            projects = {f"{study}{i:02d}" for i in range(1, size + 1)}
            for arm in arms:
                rows = self.arms[study + arm]
                first = [row for row in rows if row["stage"] == "first"]
                final = [row for row in rows if row["final"] == "1"]
                for submissions in (first, final):
                    self.assertEqual(Counter(row["project"] for row in submissions), Counter(projects))
                    self.assertEqual(total(submissions, "functional"), 2 if study == "V" else size)
                self.assertEqual(strict(rows), 7 if study + arm == "EL" else 2 if study == "V" else size)
                for row in rows:
                    with self.subTest(project=row["project"], arm=arm, stage=row["stage"]):
                        if study in "YF":
                            self.assertEqual((row["visible_pass"], row["hidden_pass"]), ("1", "1"))
                        if study in {"R", "E"}:
                            self.assertEqual((row["reviewer_a_pass"], row["reviewer_b_pass"]), ("1", "1"))
                        if study == "V":
                            passed = row["checks_passed"] == row["checks_declared"]
                            self.assertEqual(row["functional"] == "1", passed)
                            self.assertEqual(row["strict"], row["functional"])
                            if arm == "L":
                                self.assertEqual(row["ledger_outcome"], "accepted" if passed else "failed")
                        if study + arm == "FB":
                            self.assertEqual(row["ledger_outcome"], "accepted")
                        routed = study + arm in ("YS", "YL", "FS", "EL", "RP", "RL")
                        self.assertEqual(row["route_verified"], row["strict"] if routed else "")

        losses = [(r["project"], r["arm"]) for r in self.rows if r["functional"] != r["strict"]]
        self.assertEqual(losses, [("E04", "L")])
        corrections = [r for r in self.rows if r["stage"] == "correction"]
        self.assertEqual(Counter(r["project"] for r in corrections), {"V02": 2, "V04": 2})
        self.assertTrue(all(r["strict"] == "0" and r["final"] == "1" for r in corrections))

    def test_settings_counters_and_estimates(self):
        for row in self.rows:
            key = row["study"] + row["arm"]
            with self.subTest(project=row["project"], arm=key, stage=row["stage"]):
                terra = key in ("YT", "YL") or (key == "FB" and row["group"] == "code")
                self.assertEqual(row["model"], "gpt-6.1-terra" if terra else "gpt-6.3-astra")
                effort = "persistent" if row["study"] in "ER" else "medium" if terra else "high"
                self.assertEqual(row["effort"], effort)
                self.assertEqual(row["runtime"], "unknown")
                inputs = int(row["input_tokens"])
                cached = int(row["cached_input_tokens"])
                output = int(row["output_tokens"])
                self.assertTrue(0 <= cached <= inputs)
                self.assertTrue(0 <= int(row["reasoning_tokens"]) <= output)
                self.assertEqual(int(row["total_tokens"]), inputs + output)
                rates = (25, Decimal("1.25"), 125) if terra else (200, 10, 1000)
                estimate = (inputs - cached) * rates[0] + cached * rates[1] + output * rates[2]
                self.assertEqual(Decimal(row["estimated_credits"]), Decimal(estimate) / 1_000_000)
                self.assertGreater(Decimal(row["elapsed_seconds"]), 0)

    def test_arm_totals_include_unsuccessful_calls(self):
        for study, (size, arms) in STUDIES.items():
            for arm in arms:
                rows = self.arms[study + arm]
                first = sum(r["functional"] == "1" and r["stage"] == "first" for r in rows)
                tokens, credits, seconds = (total(rows, field) for field in METRICS)
                line = (f"| {study} | {arm} | {len(rows)} | {first}/{size} | {strict(rows)}/{size} "
                        f"| {tokens:,} | {credits:.6f} | {seconds:.3f} |")
                self.assertIn(line, self.report.splitlines())

    def test_all_published_comparisons_use_final_strict_passes(self):
        expected = []
        for pair in ("YSN", "YLT", "FSN", "FBP", "ELN", "RLN", "RPN", "RLP", "VLN"):
            study, trial, control = pair
            a, b = self.arms[study + trial], self.arms[study + control]
            size = STUDIES[study][0]
            grades = f"{strict(a)}/{size} vs {strict(b)}/{size}"
            values = " | ".join(f"{change(a, b, field):+.2f}%" for field in METRICS)
            expected.append(f"| {study} | {trial} vs {control} | {grades} | {values} |")
        actual = [line for line in self.report.splitlines() if line.startswith("| ") and " vs " in line
                  and not line.startswith("| Study |")]
        self.assertEqual(actual, expected)

    def test_cache_setting_and_scope_comparisons(self):
        skill, native = self.arms["YS"], self.arms["YN"]
        fresh = []
        for rows, share in ((skill, "80.35%"), (native, "94.57%")):
            inputs = total(rows, "input_tokens")
            cached = total(rows, "cached_input_tokens")
            self.assertEqual(f"{100 * cached / inputs:.2f}%", share)
            fresh.append(inputs - cached)
        self.assertEqual(fresh[0] - fresh[1], 34531)
        for pair, field, wins in (("YSN", "total_tokens", 8), ("YLT", "estimated_credits", 5)):
            study, trial, control = pair
            a, b = ({r["project"]: Decimal(r[field]) for r in self.arms[study + arm]}
                    for arm in (trial, control))
            self.assertEqual(sum(a[p] < b[p] for p in a), wins)
        ratio = total(self.arms["YL"], "estimated_credits") / total(native, "estimated_credits")
        self.assertEqual(f"{100 * (ratio - 1):+.2f}%", "-87.29%")
        self.assertEqual(f"{100 * (8 * ratio - 1):+.2f}%", "+1.71%")
        for group, expected in (("code", "-88.95%"), ("integration", "+1.62%")):
            a, b = ([r for r in self.arms[key] if r["group"] == group] for key in ("FB", "FP"))
            self.assertEqual((len(a), len(b)), (4, 4))
            self.assertEqual(f"{change(a, b, 'estimated_credits'):+.2f}%", expected)
        for key, amount, per_pass in (("EL", "26.25375", "3.75054"), ("EN", "27.94297", "3.49287")):
            rows = self.arms[key]
            credits = total(rows, "estimated_credits")
            self.assertEqual(credits, Decimal(amount))
            self.assertEqual(f"{credits / strict(rows):.5f}", per_pass)
