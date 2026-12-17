"""Synthetic offline evidence. No private logs, model calls or credentials."""
import csv
import io
import unittest

from scripts import paired_evidence as evidence


def call(arm, trial="1", task="a", **kwargs):
    record = dict.fromkeys(evidence.FIELDS, "")
    record.update(batch="dev", manifest_sha256="a" * 64, task=task, trial=trial,
                  category="cli", family="engineering", split="dev", design="locked", mode="auto",
                  base_model="gpt-6.3-astra", base_effort="high", first_arm="native",
                  arm=arm, attempt="first", role="build", status="completed", call_status="completed",
                  requested_model="gpt-6.3-astra", accepted_model="gpt-6.3-astra", observed_model="unknown",
                  requested_effort="high", accepted_effort="high", observed_effort="unknown",
                  verified=1, grade_ok=1, scope_ok=1, review_required=0, usage_final=1, reused=0,
                  initial_cached=0, input_tokens=100, cached_input_tokens=75, output_tokens=10,
                  reasoning_tokens=6, reported_tokens=110, reroutes=0, tools=0,
                  elapsed_s=2, process_s=1.5, turn_s=1, policy_ms=4, grade_s=.4)
    record.update(kwargs)
    return record


def csv_data(*rows):
    content = io.StringIO()
    writer = csv.DictWriter(content, fieldnames=evidence.FIELDS)
    writer.writeheader()
    writer.writerows(rows)
    content.seek(0)
    return content


def analyse(*rows, draws=0, tasks=()):
    return evidence.analyse(csv_data(*rows), draws=draws, tasks=tasks)


def score(*rows, draws=0):
    return analyse(*rows, draws=draws)["cohorts"]


class PairedEvidenceTests(unittest.TestCase):
    def test_protocol_issues_are_visible_and_can_block_release_replay(self):
        for change, issue in (
            (dict(tools=1), "unexpected_or_unknown_tools"),
            (dict(reroutes=1), "rerouted_or_unknown"),
            (dict(grade_exit=1), "inconsistent_grade_exit"),
            (dict(requested_effort="low", accepted_effort="low"), "locked_effort_changed"),
            (dict(requested_model="other", accepted_model="other"), "locked_model_changed"),
            (dict(observed_effort="low"), "observed_effort_changed"),
            (dict(accepted_model="other"), "unconfirmed_model"),
            (dict(review_required=1, verified=0), "review_requirement_changed"),
        ):
            with self.subTest(issue=issue):
                pair = [call("native"), call("lane", **change)]
                self.assertEqual(score(*pair)[0]["protocol_issues"][issue], 1)
                with self.assertRaisesRegex(ValueError, "protocol"):
                    evidence.analyse(csv_data(*pair), draws=0, strict=True)
        with self.assertRaisesRegex(ValueError, "incomplete"):
            evidence.analyse(csv_data(call("native")), draws=0, strict=True)

    def test_independent_model_and_thinking_permissions_apply_to_lane_only(self):
        for design in ("model", "thinking", "adapt"):
            native = call("native", design=design)
            lane = call("lane", design=design, requested_model="other", accepted_model="other",
                        requested_effort="low", accepted_effort="low")
            issues = score(native, lane)[0]["protocol_issues"]
            self.assertEqual("locked_effort_changed" in issues, design == "model")
            self.assertEqual("locked_model_changed" in issues, design == "thinking")
            changed = dict(native, requested_effort="max", accepted_effort="max")
            self.assertIn("locked_effort_changed", score(changed, lane)[0]["protocol_issues"])

    def test_disjoint_usage_estimates_and_no_cache_sensitivity(self):
        report, = score(call("native"), call("lane", initial_cached=50, cached_input_tokens=50))
        final = report["final"]
        native = final["arms"]["native"]
        self.assertEqual((native["tokens"], native["reasoning_tokens"]), (110, 6))
        self.assertEqual(native["uncached_input_tokens"], 25)
        self.assertAlmostEqual(native["standard_credits"], .01575)
        self.assertAlmostEqual(native["no_cache_credits"], .03)
        self.assertEqual(native["per_accepted"]["elapsed_s"], 2)
        self.assertEqual(final["paired"]["tokens"]["change"], 0)
        self.assertIsNone(final["paired"]["accepted"]["ci95"])
        self.assertEqual(report["final_groups"]["cache"]["any_hit"]["pairs"], 1)
        self.assertEqual(report["all_recorded"]["native"]["unobserved_models"], 1)

    def test_failed_check_correction_and_independent_review_count_only_once(self):
        first = call("lane", family="aider", grade_ok=0, verified=0, checks_passed=2,
                     checks_total=3, failure="checks", review_required=1)
        corrected = call("lane", family="aider", attempt="correction", review_required=1,
                         review_ok=1, independent=1, checks_passed=3, checks_total=3)
        review = call("lane", family="aider", attempt="correction", role="review",
                      accepted_model="gpt-6-luna", requested_model="gpt-6-luna", elapsed_s="")
        native = call("native", family="aider")
        report, = score(native, first, corrected, review)
        before, after = [report[k]["arms"]["lane"] for k in ("first", "final")]
        self.assertEqual((before["accepted"], before["tokens"]), (0, 110))
        self.assertIsNone(before["per_accepted"]["standard_credits"])
        self.assertEqual(after["numbered_checks"], dict(pairs=1, passed=3, tests=3))
        self.assertEqual((after["calls"], after["tokens"], after["elapsed_s"]), (3, 330, 4))
        self.assertEqual((after["accepted"], after["corrections"], after["reviews"]), (1, 1, 1))
        self.assertEqual(after["failures"], {"checks": 1})
        self.assertAlmostEqual(after["standard_credits"], 2 * .01575 + (25*2.5 + 75*.25 + 10*12.5)/1e6)
        totals = analyse(native, first, corrected, review)["accounting"]["totals"]
        self.assertEqual((totals["elapsed_s"], totals["tokens"]), (6, 440))
        incomplete, = score(native, first)
        self.assertEqual(incomplete["first"]["pairs"], 1)
        self.assertEqual(incomplete["final"]["pairs"], 0)
        self.assertEqual(incomplete["all_recorded"]["lane"]["recorded_tokens"], 110)

    def test_failed_review_counts_functional_quality_and_charges(self):
        blocked = call("lane", verified=0, review_required=1, review_ok=0, independent=1, failure="review_block")
        review = call("lane", role="review")
        report, = score(call("native"), blocked, review)
        after = report["final"]["arms"]["lane"]
        self.assertEqual((after["functional"], after["accepted"], after["tokens"]), (1, 0, 220))
        self.assertEqual(report["final"]["required_review_regressions"], {"functional": 0, "accepted": 1})
        self.assertEqual(report["final"]["paired"]["accepted"]["change"], -100)
        with self.assertRaisesRegex(ValueError, "unsupported"):
            score(call("native"), dict(blocked, verified=1, independent=0, review_ok=1), review)
        with self.assertRaisesRegex(ValueError, "unsupported"):
            score(call("native"), dict(blocked, verified=1))

    def test_missing_arms_preserve_recorded_cost_and_complete_pairs(self):
        report, = score(call("native"), call("lane"), call("native", "2", "b"),
                        call("lane", "2", "b", status="missing", call_status="missing", verified=""))
        self.assertEqual((report["planned_pairs"], report["final"]["pairs"]), (2, 1))
        self.assertEqual(report["final"]["missing_arms"], {"lane": 1})
        self.assertEqual(report["all_recorded"]["native"]["recorded_tokens"], 220)
        self.assertEqual(report["final"]["arms"]["native"]["tokens"], 110)
        none, = score(call("lane"))
        self.assertEqual(none["final"], {"pairs": 0, "missing_arms": {"native": 1}})

    def test_error_and_incomplete_usage_do_not_disappear(self):
        incomplete = call("lane", status="error", call_status="timeout", verified=0, grade_ok="",
                          scope_ok="", failure="build_timeout", usage_final=0, elapsed_s="")
        report, = score(call("native"), incomplete)
        self.assertEqual(report["all_recorded"]["lane"]["recorded_tokens"], 110)
        self.assertEqual(report["all_recorded"]["lane"]["unconfirmed_usage"], 1)
        self.assertEqual(report["final"]["pairs"], 1)
        lane = report["final"]["arms"]["lane"]
        self.assertEqual((lane["accepted"], lane["graded"]), (0, 0))
        self.assertEqual(lane["failures"], {"build_timeout": 1})
        for key in ("tokens", "standard_credits", "elapsed_s"):
            self.assertIsNone(lane[key])
            self.assertIsNone(report["final"]["paired"][key])
        self.assertIsNone(lane["input_tokens"])

    def test_unknown_model_cache_or_reroute_never_borrows_a_rate(self):
        for changes in (dict(accepted_model="gpt-6-invented"), dict(accepted_model="unknown"),
                        dict(reroutes=1), dict(observed_model="gpt-6-sol"), dict(cached_input_tokens="")):
            with self.subTest(changes=changes):
                report, = score(call("native"), call("lane", **changes))
                self.assertIsNone(report["final"]["paired"]["standard_credits"])
                self.assertEqual(report["final"]["arms"]["lane"]["tokens"], 110)

    def test_resampling_pairs_by_task_keeps_repeats_and_order_groups(self):
        rows = []
        for i, task in enumerate(("a", "a", "a", "b")):
            for arm in evidence.ARMS:
                secs = 2 if arm == "native" else 1 if task == "a" else 3
                rows.append(call(arm, str(i), task, elapsed_s=secs, first_arm=evidence.ARMS[i % 2]))
        report, = score(*rows, draws=250)
        reversed_report, = score(*reversed(rows), draws=250)
        self.assertEqual(report, reversed_report)
        self.assertEqual((report["final"]["tasks"], report["final"]["pairs"]), (2, 4))
        delta = report["final"]["paired"]["elapsed_s"]
        self.assertEqual((delta["change"], delta["macro_change"], delta["ci95"]), (-25, 0, [-50, 50]))
        self.assertEqual(report["final_groups"]["first_arm"]["lane"]["pairs"], 2)
        self.assertEqual(report["final"]["arms"]["lane"]["distribution"]["elapsed_s"], dict(median=1, p95=3))

    def test_manifest_and_design_boundaries_prevent_pooling(self):
        rows = [call(arm, trial, design=design, manifest_sha256=sha * 64)
                for arm in evidence.ARMS for trial, design, sha in (
                    ("1", "locked", "a"), ("2", "adapt", "a"), ("1", "locked", "b"))]
        self.assertEqual([r["planned_pairs"] for r in score(*rows)], [1, 1, 1])

    def test_disjoint_files_replay_without_duplicate_headers_or_charges(self):
        first = [call(arm, family="humanevalplus") for arm in evidence.ARMS]
        second = [call(arm, "2", "b", family="mbppplus") for arm in evidence.ARMS]
        joined = evidence.analyse(csv_data(*first), draws=0, additional=[csv_data(*second)])
        self.assertEqual(joined, analyse(*first, *second))
        with self.assertRaises(ValueError):
            evidence.analyse(csv_data(*first), draws=0, additional=[csv_data(*first)])
        with self.assertRaises(ValueError):
            evidence.analyse(csv_data(*first), draws=0, additional=[io.StringIO("task,arm\\n")])

    def test_task_filter_preserves_repeats_and_rejects_absent_ids(self):
        rows = [call(arm, str(i), task=task) for arm in evidence.ARMS
                for i, task in enumerate(("a", "b", "a", "c"))]
        report = analyse(*rows, tasks=("a", "b"))
        self.assertEqual(report["task_filter"], ["a", "b"])
        self.assertEqual(report["cohorts"][0]["final"]["pairs"], 3)
        self.assertEqual(report["accounting"]["unique_calls"], 6)
        with self.assertRaisesRegex(ValueError, "absent"):
            analyse(*rows, tasks=("a", "absent"))

    def test_original_and_reused_controls_are_charged_once(self):
        direct = [call(arm) for arm in evidence.ARMS]
        contrasts = [call(arm, trial, design=design, manifest_sha256="b"*64, first_arm="historical_native",
                          control_manifest_sha256="a"*64, control_trial="1", reused=int(arm == "native"))
                     for trial, design in (("2", "adapt"), ("3", "thinking")) for arm in evidence.ARMS]
        report = analyse(*direct, *contrasts)
        self.assertEqual([r["final"]["pairs"] for r in report["cohorts"]], [1, 1, 1])
        totals = report["accounting"]
        self.assertEqual((totals["unique_calls"], totals["reused_references"]), (4, 2))
        self.assertEqual(totals["totals"]["tokens"], 440)
        extra = analyse(*contrasts)["accounting"]
        self.assertEqual((extra["direct_calls"], extra["unique_external_controls"]), (2, 1))
        self.assertEqual((extra["direct_totals"]["tokens"], extra["totals"]["tokens"]), (220, 330))
        self.assertEqual((extra["direct_totals"]["elapsed_s"], extra["totals"]["elapsed_s"]), (4, 6))
        for changes in (dict(accepted_model="gpt-6-luna"), dict(reused=0), dict(reroutes=1),
                        dict(grade_s=.1), dict(control_trial=""), dict(control_manifest_sha256="b"*64)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                analyse(*direct, dict(contrasts[0], **changes), *contrasts[1:])

    def test_invalid_rows_and_mismatched_pairs_fail_closed(self):
        native, lane = call("native"), call("lane")
        for invalid in (dict(cached_input_tokens=101), dict(reported_tokens=89), dict(reasoning_tokens=11),
                        dict(elapsed_s="nan"), dict(verified="yes"), dict(arm="other"), dict(first_arm="lane"),
                        dict(spec_sha256="b" * 64), dict(design="model"), dict(checks_passed=1, checks_total=2)):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                score(native, dict(lane, **invalid))
        with self.assertRaises(ValueError):
            score(native, native, lane)
        with self.assertRaises(ValueError):
            score(native, lane, dict(lane, attempt="correction"))
        with self.assertRaises(ValueError):
            evidence.analyse(io.StringIO("task,role\na,build\n"))


if __name__ == "__main__":
    unittest.main()
