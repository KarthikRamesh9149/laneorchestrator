"""Compare the published family tables with a replay of their public evidence."""
import unittest

from scripts import replay_release as release
from tests.test_paired_evidence import call, csv_data


def paired(row, metric, digits=0):
    values = [row[arm][metric] for arm in ("native", "lane")]
    if values == [None, None]:
        return "n/a"
    return " / ".join(f"{v:,.{digits}f}" if v is not None else "n/a" for v in values)


def interval(effect):
    def signed(value):
        return f"{value:+.2f}".replace("-", "−") if value else "0.00"

    low, high = effect["ci95"]
    return f"{signed(effect['change'])} [{signed(low)}, {signed(high)}]"


class ReleaseReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = release.replay()
        cls.coverage = (release.REPORT / "coverage.md").read_text(encoding="utf-8")
        cls.tables = {}
        for block in cls.coverage.split("\n\n"):
            if block.startswith("|"):
                header, _, *rows = [[c.strip() for c in line.strip("|").split("|")]
                                    for line in block.splitlines()]
                cls.tables[tuple(header[:2])] = rows

    def test_inventory_separates_repeated_exposures_and_reused_controls(self):
        data = self.result
        self.assertEqual((data["files"], data["registrations"]), (17, 16))
        self.assertEqual((data["all_pairs"], data["distinct_tasks"]), (1220, 1101))
        self.assertEqual((data["excluded_pairs"], data["unique_calls"]), (119, 2593))
        self.assertEqual(data["reused_references"], 48)
        self.assertEqual(data["all_calls_by_arm"], {"native": 1272, "lane": 1321})
        self.assertEqual(data["family_calls_by_arm"], {"native": 1200, "lane": 1201})

    def test_all_published_quality_and_usage_rows(self):
        for group, label, count, heading in (("families", "Family", 10, "Attempted / total"),
                                             ("supplements", "Group", 3, "Attempted / plan")):
            quality, usage = [], []
            for name, item in self.result[group].items():
                scores = [paired(item[view], k) for view in ("first", "final")
                          for k in ("functional", "accepted")]
                quality.append([name, f"{item['pairs']}/{item['population']}", *scores])
                final = item["final"]
                counts = [paired(final, k) for k in ("calls", "corrections", "reviews", "tokens")]
                usage.append([name, *counts, paired(final, "standard_credits", 2), paired(final, "elapsed_s", 1)])
            self.assertEqual(len(quality), count)
            self.assertEqual(quality, self.tables[label, heading])
            self.assertEqual(usage, self.tables[label, "Calls"])

    def test_h_paired_changes_and_intervals(self):
        metrics = ("functional", "accepted", "tokens", "standard_credits", "elapsed_s")
        rows = [[name, *(interval(item["changes"][k]) for k in metrics)]
                for name, item in self.result["supplements"].items()]
        self.assertEqual(rows, self.tables["Group", "Functional pp"])

    def test_timeout_costs_stay_unknown_with_complete_pair_sensitivity(self):
        self.assertEqual(self.result["unconfirmed_usage"], 2)
        group = self.result["families"]["Terminal-Bench 2.0"]
        for view in ("first", "final"):
            for arm in ("native", "lane"):
                self.assertIsNone(group[view][arm]["tokens"])
                self.assertIsNone(group[view][arm]["standard_credits"])
                self.assertGreater(group[view][arm]["elapsed_s"], 540)
        subset = group["complete_usage"]
        self.assertEqual((subset["pairs"], group["pairs"]), (8, 9))
        self.assertIn(f"Those pairs used {paired(subset, 'tokens')} tokens and "
                      f"{paired(subset, 'standard_credits', 2)} estimated credits.", self.coverage)

    def test_duplicate_ids_and_mismatched_sources_are_rejected(self):
        rows = [call("native"), call("lane")]
        with self.assertRaisesRegex(ValueError, "duplicate source"):
            release.analyse([csv_data(*rows)], rows)
        with self.assertRaisesRegex(ValueError, "metadata mismatch"):
            release.analyse([csv_data(*rows)], [dict(rows[0], family="aider")])
        repeated = [dict(row, manifest_sha256="b" * 64) for row in rows]
        with self.assertRaisesRegex(ValueError, "multiple primary trials"):
            release.analyse([csv_data(*rows, *repeated)], rows[:1])

    def test_one_missing_cache_counter_only_suppresses_affected_credit_total(self):
        rows = [call("native"), call("lane", cached_input_tokens=""),
                call("native", trial="2", task="b"), call("lane", trial="2", task="b")]
        result = release.analyse([csv_data(*rows)], rows[::2])
        family = result["families"]["Original engineering"]
        self.assertEqual(family["final"]["lane"]["tokens"], 220)
        self.assertIsNone(family["final"]["lane"]["standard_credits"])
        self.assertAlmostEqual(family["final"]["native"]["standard_credits"], .0315)
        known = family["complete_usage"]
        self.assertEqual(known["pairs"], 1)
        self.assertEqual(known["native"]["tokens"], known["lane"]["tokens"])
        self.assertEqual(known["native"]["tokens"], 110)

    def test_protocol_is_checked_even_for_excluded_contrasts(self):
        rows = [call("native"), call("lane")]
        extra = [dict(r, trial="2", design="adapt", tools=1) for r in rows]
        with self.assertRaisesRegex(ValueError, "protocol"):
            release.analyse([csv_data(*rows, *extra)], rows[:1])
