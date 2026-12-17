"""Check the archived comparison's arithmetic without calling a model."""
import csv
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
import unittest


REPORT = Path(__file__).resolve().parents[1] / "reports" / "2026-12-17-native-comparison.csv"


class NativeComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with REPORT.open(encoding="utf-8", newline="") as stream:
            cls.rows = list(csv.DictReader(stream))

    def test_pairs_include_pilots_and_corrections(self):
        pairs = defaultdict(list)
        for row in self.rows:
            pairs[row["study"], row["task"], row["effort"]].append(row)
        self.assertEqual(Counter(study for study, _, _ in pairs), {
            "owner-pilot": 4, "owner-candidate": 8, "owner-reverse": 8,
            "nested": 18, "specialist": 15, "public-pilot": 8,
            "public-repeat": 8, "public-fresh": 8, "correction": 1,
        })
        for key, pair in pairs.items():
            with self.subTest(pair=key):
                self.assertCountEqual([row["arm"] for row in pair], ["native", "skill"])
                for field in ("model", "revision", "suite", "tests", "supplementary_cases"):
                    self.assertEqual(pair[0][field], pair[1][field], field)
        for arm in ("native", "skill"):
            initial = [r for r in self.rows if r["arm"] == arm and
                       r["study"] in ("public-repeat", "public-fresh")]
            fixes = [r for r in self.rows if r["arm"] == arm and r["study"] == "correction"]
            self.assertEqual(len({r["task"] for r in initial}), 16)
            self.assertEqual([r["task"] for r in initial if r["accepted"] == "0"], ["list-ops"])
            self.assertEqual([r["task"] for r in fixes if r["accepted"] == "1"], ["list-ops"])

    def test_disjoint_counters_and_measured_times(self):
        for row in self.rows:
            with self.subTest(study=row["study"], task=row["task"], arm=row["arm"], effort=row["effort"]):
                fresh, cached, output = (int(row[k]) for k in ("uncached", "cached", "output"))
                self.assertGreaterEqual(min(fresh, cached, output), 0)
                self.assertTrue(0 <= int(row["initial_cached"]) <= cached)
                self.assertTrue(0 <= int(row["reasoning_in_output"]) <= output)
                self.assertEqual(fresh + cached + output, int(row["reported"]))
                self.assertEqual(200 * fresh + 10 * cached + 1000 * output,
                                 Decimal(row["standard_credits"]) * 1_000_000)
                self.assertEqual(Decimal(row["turn_ms"]) + Decimal(row["separate_routing_ms"]),
                                 Decimal(row["elapsed_s"]) * 1000)
                passed = (row["scope_ok"] == "1" and row["tests"] == row["passed"]
                          and row["supplementary_failures"] == "0")
                self.assertEqual(row["accepted"], str(int(passed)))
