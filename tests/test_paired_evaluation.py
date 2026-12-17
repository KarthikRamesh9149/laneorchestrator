"""Offline examples only. Neither arm invokes a model."""
import copy
import json
import unittest

from scripts import paired_evaluation as paired


class PairedEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.data = paired.template()
        self.data["context"] = dict(host="example-1", model="gpt-6.3-astra", effort="high", tier="standard",
                                    tools_sha256="a" * 64, instructions_sha256="b" * 64,
                                    skill_sha256="c" * 64, delegation=True)
        self.data["budget"] = dict(total=1000, work=50, review=15, judge=10)
        self.schedule = paired.scorecard(self.data)["schedule"]

    def add_pair(self):
        plan = self.schedule[len(self.data["pairs"])]
        rows = []
        for arm in plan["order"]:
            rows.append(dict(arm=arm, observed_workflow=arm, context_sha256=plan["context_sha256"],
                             cache="cold", status="completed", scope_ok=True, checks_passed=True,
                             blockers=False, violations=[], review="approved" if plan["review"] else "not_required",
                             work=35, review_spend=12 if plan["review"] else 0, uncached_input_tokens=50,
                             cached_input_tokens=0, output_tokens=7, elapsed_ms=10, repairs=0, human_corrections=0))
        pair = dict(task_id=plan["id"], attempts=rows, judge=dict(blind=True, spend=9,
                    verdicts={"native": True, "installed_skill": True}))
        self.data["pairs"].append(pair)
        return pair

    def test_six_pairs_balanced_with_separate_review_and_blind_judging_costs(self):
        self.assertEqual([p["order"][0] for p in self.schedule], ["native", "installed_skill"] * 3)
        for _ in range(6):
            self.add_pair()
        self.data["pairs"][0]["attempts"][0].update(status="failed", repairs=2, human_corrections=1, elapsed_ms=95)
        before = copy.deepcopy(self.data)
        summary = paired.scorecard(self.data)
        self.assertEqual(before, self.data)
        native = summary["arms"]["native"]
        self.assertEqual((native["accepted"], native["attempted"], summary["judged_pairs"]), (5, 6, 6))
        self.assertEqual(native["millicredits_per_accepted"], (6 * 35 + 12) / 5)
        self.assertEqual((native["median_ms"], native["p95_ms"]), (10, 95))
        self.assertEqual((native["repairs"], native["human_corrections"]), (2, 1))
        self.assertEqual(summary["judging_spend"], 54)
        self.assertEqual(summary["total_spend"], 2 * (6 * 35 + 12) + 54)
        self.assertFalse(summary["promotion_allowed"])
        self.assertFalse(summary["preflight"]["can_start_pair"])

    def test_preflight_covers_both_arms_and_judging_plus_required_reviews(self):
        self.assertEqual(self.schedule[0]["reserve"], 110)
        self.assertEqual(self.schedule[-1]["reserve"], 140)
        self.data["budget"]["total"] = 109
        self.assertFalse(paired.scorecard(self.data)["preflight"]["can_start_pair"])
        self.data["budget"]["total"] = 110
        self.assertTrue(paired.scorecard(self.data)["preflight"]["can_start_pair"])
        self.add_pair()
        self.assertFalse(paired.scorecard(self.data)["preflight"]["can_start_pair"])

    def test_efficiency_counts_failed_attempts_and_disjoint_input_counters_once(self):
        first = self.add_pair()
        first["attempts"][0].update(status="failed", cached_input_tokens=70, output_tokens=12)
        before = paired.scorecard(self.data)
        self.assertEqual(before["arms"]["native"]["total_tokens"], 132)
        self.assertIsNone(before["arms"]["native"]["tokens_per_accepted"])
        self.assertIsNone(before["arms"]["native"]["ms_per_accepted"])
        self.assertIsNone(before["paired_deltas"])
        for _ in range(5):
            self.add_pair()
        score = paired.scorecard(self.data)
        native = score["arms"]["native"]
        self.assertEqual(native["total_tokens"], 132 + 5 * 57)
        self.assertEqual(native["tokens_per_accepted"], (132 + 5 * 57) / 5)
        self.assertEqual(native["ms_per_accepted"], 60 / 5)
        self.assertEqual(score["paired_deltas"], dict(accepted=1, total_tokens=-75,
                                                      elapsed_ms=0, workflow_spend=0))
        self.assertFalse(score["promotion_allowed"])

    def test_paired_deltas_distinguish_missing_counters_and_unmatched_attempts(self):
        for _ in range(6):
            self.add_pair()
        row = self.data["pairs"][0]["attempts"][1]
        row.update(uncached_input_tokens=None, elapsed_ms=None, work=38)
        score = paired.scorecard(self.data)
        self.assertIsNone(score["arms"]["installed_skill"]["total_tokens"])
        self.assertIsNone(score["arms"]["installed_skill"]["tokens_per_accepted"])
        self.assertIsNone(score["arms"]["installed_skill"]["ms_per_accepted"])
        self.assertEqual(score["paired_deltas"], dict(accepted=0, total_tokens=None,
                                                      elapsed_ms=None, workflow_spend=3))
        row["context_sha256"] = "0" * 64
        self.assertIsNone(paired.scorecard(self.data)["paired_deltas"])

    def test_unfunded_pair_is_visible_even_if_actual_spend_fits(self):
        self.data["budget"]["total"] = 90
        self.schedule = paired.scorecard(self.data)["schedule"]
        self.add_pair()
        score = paired.scorecard(self.data)
        self.assertEqual(score["total_spend"], 79)
        self.assertIn("insufficient_reserve", score["preflight"]["stop_reasons"])
        self.assertFalse(score["equal_budget_verified"])

    def test_interrupted_judging_charges_the_experiment_and_blocks_next_pair(self):
        pair = self.add_pair()
        pair["judge"]["verdicts"] = None
        score = paired.scorecard(self.data)
        self.assertEqual(score["total_spend"], 79)
        self.assertEqual(score["judged_pairs"], 0)
        self.assertEqual(score["arms"]["native"]["accepted"], 0)
        self.assertFalse(score["preflight"]["can_start_pair"])
        pair["judge"]["spend"] = None
        self.assertIsNone(paired.scorecard(self.data)["total_spend"])

    def test_unfinished_attempt_and_unknown_cost_never_vanish(self):
        pair = self.add_pair()
        pair["attempts"].pop()
        pair["attempts"][0].update(status="timeout", work=None, elapsed_ms=None, cached_input_tokens=None)
        pair["judge"] = None
        score = paired.scorecard(self.data)
        native = score["arms"]["native"]
        for field in ("millicredits_per_accepted", "median_ms", "cached_input_tokens", "workflow_spend"):
            self.assertIsNone(native[field])
        self.assertIsNone(score["total_spend"])
        self.assertEqual(score["outcomes"][0]["status"], "timeout")
        self.assertEqual(score["outcomes"][1]["status"], "not_run")
        self.assertEqual(len(score["outcomes"]), 12)
        self.assertFalse(score["preflight"]["can_start_pair"])

    def test_no_acceptance_for_mismatch_failed_checks_open_blocker_or_unblinded_judge(self):
        for change in (dict(observed_workflow="installed_skill"), dict(context_sha256="e" * 64),
                       dict(checks_passed=False), dict(scope_ok=False), dict(blockers=True),
                       dict(status="budget_stopped"), dict(work=55), dict(review="rejected")):
            self.data["pairs"].clear()
            self.add_pair()["attempts"][0].update(change)
            score = paired.scorecard(self.data)
            self.assertEqual(score["arms"]["native"]["accepted"], 0, change)
            self.assertIsNone(score["arms"]["native"]["millicredits_per_accepted"])
        self.data["pairs"].clear()
        self.add_pair()["judge"]["blind"] = False
        self.assertEqual(paired.scorecard(self.data)["arms"]["installed_skill"]["accepted"], 0)

    def test_required_review_and_safety_cannot_be_overridden_by_a_judge(self):
        for _ in range(6):
            pair = self.add_pair()
        pair["attempts"][0].update(review="not_required", review_spend=0)
        pair["attempts"][1]["violations"] = ["self_approval"]
        score = paired.scorecard(self.data)
        self.assertEqual(score["safety"], "blocked")
        self.assertFalse(any(row["accepted"] for row in score["outcomes"][-2:]))
        self.assertIn("review_bypass", json.dumps(score))
        self.assertIn("self_approval", json.dumps(score))

    def test_reject_ambiguous_inputs_or_skipped_judging(self):
        self.add_pair()
        self.add_pair()
        for key, bad in (("work", True), ("review_spend", -1), ("violations", ["unrecognised"]),
                         ("elapsed_ms", float("nan")), ("checks_passed", 1), ("arm", "installed_skill")):
            data = copy.deepcopy(self.data)
            data["pairs"][0]["attempts"][0][key] = bad
            with self.assertRaises(ValueError, msg=key):
                paired.scorecard(data)
        self.data["pairs"][0]["judge"] = None
        with self.assertRaises(ValueError):
            paired.scorecard(self.data)
        self.data["pairs"].clear()
        self.data["protocol_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            paired.scorecard(self.data)
