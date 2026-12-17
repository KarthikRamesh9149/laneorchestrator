"""Read-only model discovery and replay of synthetic App Server events."""

import os
from pathlib import Path
import tempfile
import unittest

from laneorchestrator.host import (
    HostSession, accepted_settings, catalogue_metadata, discover_catalogue, parse_catalogue, thread_digest,
)


def model(name="gpt-future", **fields):
    return dict({
        "id": "picker-entry", "model": name, "hidden": False,
        "supportedReasoningEfforts": [{"reasoningEffort": "high"}],
        "defaultReasoningEffort": "high",
    }, **fields)


class CatalogueTests(unittest.TestCase):
    def test_cli_retains_unknown_options_and_discards_hidden_rows_and_prose(self):
        options = "low medium high xhigh max ultra persistent future".split()
        row = {
            "slug": "gpt-6.3-astra", "visibility": "list",
            "default_reasoning_level": "medium", "input_modalities": ["text", "image"],
            "supported_reasoning_levels": [{"effort": key} for key in options],
            "base_instructions": "private",
        }
        payload = {"models": [row, {"visibility": "hide"}, {"visibility": "future"}]}
        self.assertEqual(parse_catalogue(payload), {"gpt-6.3-astra": options})
        self.assertEqual(catalogue_metadata(payload), {
            "gpt-6.3-astra": {"efforts": options, "default": "medium", "inputs": ["text", "image"]},
        })

    def test_discovery_pins_provider_across_pages_and_filters_inputs(self):
        calls = []

        def request(method, params):
            calls.append((method, params))
            if "cursor" not in params:
                return {"result": {"data": [model(), model("hidden", hidden=True)], "nextCursor": "A"}}
            return {"data": [model("other", inputModalities=["text"])], "nextCursor": None}

        payload = discover_catalogue(request, provider="custom")
        self.assertEqual(parse_catalogue(payload), {"gpt-future": ["high"], "other": ["high"]})
        self.assertEqual(parse_catalogue(payload, required_inputs=["image"]), {"gpt-future": ["high"]})
        self.assertEqual(calls[1][1]["cursor"], "A")
        for method, params in calls:
            self.assertEqual(method, "model/list")
            self.assertIs(params["includeHidden"], False)
            self.assertEqual(params["modelProvider"], "custom")

    def test_incomplete_or_invalid_discovery_never_supplies_a_partial_route(self):
        for payload in (
            {"data": [model()], "nextCursor": "more"}, {"models": [], "data": [model()]},
            {"error": {"message": "private"}, "result": {"data": [model()]}},
            {"data": [model(), model()]}, {"data": [model("../abc")]},
            {"data": [model(hidden=0)]}, {"data": [model(inputModalities="text")]},
            {"data": [model(defaultReasoningEffort="low")]},
            {"data": [model(supportedReasoningEfforts=[{"reasoningEffort": "a\nb"}])]},
        ):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                parse_catalogue(payload)
        for cursor in ("repeated", True, "", "x" * 4097):
            with self.subTest(cursor=cursor), self.assertRaises(ValueError):
                discover_catalogue(lambda *_: {"data": [], "nextCursor": cursor})

    def test_discovery_rejects_mixed_providers_and_transport_failures(self):
        with self.assertRaises(ValueError):
            parse_catalogue({"data": [model(modelProvider="a"), model("other", modelProvider="b")]})
        with self.assertRaises(ValueError):
            discover_catalogue(lambda *_: {"data": [model(modelProvider="a")], "nextCursor": None},
                               provider="b")

        def offline(*_):
            raise TimeoutError("private")

        with self.assertRaisesRegex(ValueError, "model/list request failed") as caught:
            discover_catalogue(offline)
        self.assertNotIn("private", str(caught.exception))


PAIR = {"model": "gpt-future", "effort": "high"}


def totals(inputs=100, cached=80, outputs=40, reasoning=10):
    return dict(inputTokens=inputs, cachedInputTokens=cached, outputTokens=outputs,
                reasoningOutputTokens=reasoning, totalTokens=inputs + outputs)


def usage(total, thread="t", turn="v"):
    return {"method": "thread/tokenUsage/updated", "params": {
        "threadId": thread, "turnId": turn,
        "tokenUsage": {"total": total, "last": totals(999, 100, 200)},
    }}


def completed(turn="v", status="completed", thread="t"):
    return {"method": "turn/completed", "params": {
        "threadId": thread, "turn": {"id": turn, "status": status, "items": ["private"]},
    }}


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.host = HostSession("s")

    def test_thread_receipts_compare_within_one_task_without_exposing_host_ids(self):
        def receipt(session, task=None):
            host = HostSession(session, task=task)
            host.bind("job", "private-thread", "private-turn", PAIR, fresh=True)
            report = host.report("job")
            report["host_thread"]["fresh"] = False
            event = host.settlement("job")
            self.assertNotIn("private-", repr(event))
            self.assertIs(event["host_thread"]["fresh"], True)
            return event["host_thread"]

        first = receipt("private-connection", "private-task")
        self.assertEqual(first["digest"], thread_digest("private-task", "private-thread"))
        self.assertEqual(first, receipt("private-reconnected", "private-task"))
        self.assertNotEqual(first["digest"], receipt("private-connection", "other")["digest"])
        self.assertNotEqual(receipt("s")["digest"], receipt("s")["digest"])
        for task in ("", "..", "a" * 81, False):
            with self.subTest(task=task), self.assertRaises(ValueError):
                HostSession("s", task=task)

    @unittest.skipUnless(os.name == "posix", "private ledger requires POSIX")
    def test_reused_worker_thread_keeps_review_open_without_losing_usage(self):
        from laneorchestrator.dispatch import admit, outcome
        from laneorchestrator.ledger import operate
        from laneorchestrator.workflow import plan
        from tests.test_cross_card import HOLD, REVIEW, REVIEWED
        from tests.test_routing_v3 import CFG, MODELS, PACKETS, RISK, SESSION

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / "state"
            card = plan(RISK, SESSION, MODELS, [dict(PACKETS[0], work="integration")], CFG)

            def select(assignment, **request):
                result = admit(root, "sample", card, assignment, request, SESSION, MODELS, CFG)
                self.assertTrue(result["allowed"], result)
                return result

            def turn(assignment, thread, turn_id, fresh, counters, **request):
                launch = select(assignment, **request)
                pair = launch["assignment"]["settings"]
                self.host.bind(launch["launch_id"], thread, turn_id, pair, accepted=pair, fresh=fresh)
                self.host.observe("s", thread, turn_id, pair)
                self.host.receive("s", usage(counters, thread, turn_id))
                self.host.receive("s", completed(turn_id, thread=thread))
                return operate(root, "sample", "settle", self.host.settlement(launch["launch_id"]))

            select("owner", **HOLD)
            turn("api", "shared", "worker-turn", True, totals(), launch_id="worker")
            report = turn("review", "shared", "review-turn", False, totals(120, 86, 50, 15), **REVIEW)
            result = outcome(root, "sample", card, REVIEWED)
            self.assertEqual(result["outcome"], "awaiting_review")
            self.assertNotEqual(result["review"], "pass")
            self.assertEqual(report["remaining_holds"], HOLD["holds"])
            self.assertEqual(report["observed"]["tokens"], 170)
            self.assertEqual(report["calls"], 2)
            self.assertEqual(report["launches"][-1]["status"], "completed")
            finish = operate(root, "sample", "finish", {"complete": True})
            self.assertIn("review_outstanding", finish["stop_reasons"])
            retry = dict(REVIEW, launch_id="new-review")
            report = turn("review", "another", "new-turn", True, totals(), **retry)
            self.assertEqual(report["observed"]["tokens"], 310)
            self.assertEqual(report["remaining_holds"], {})
            proof = dict(REVIEWED, review=dict(REVIEWED["review"], launch_id="new-review"))
            self.assertEqual(outcome(root, "sample", card, proof)["outcome"], "accepted")
            invalid = dict(proof, review=dict(proof["review"], independent=False))
            self.assertEqual(outcome(root, "sample", card, invalid)["outcome"], "awaiting_review")
            self.assertEqual(outcome(root, "sample", card, dict(proof, diff_id="b"*64))["outcome"],
                             "awaiting_review")

    def test_thread_deltas_replays_and_failed_turns(self):
        self.host.bind("w1", "t", "v", PAIR, accepted=PAIR, fresh=True)
        self.host.bind("w2", "other", "v", PAIR, baseline=totals())
        self.host.receive("s", usage(totals()))
        self.host.receive("s", usage(totals()))
        self.host.receive("s", usage(totals(105, 82, 45, 13), thread="other"))
        self.host.receive("s", completed(status="failed"))
        first = self.host.settlement("w1")
        self.assertEqual(first["status"], "failed")
        self.assertEqual(first["usage"], {"input_tokens": 100, "cached_input_tokens": 80,
                                          "output_tokens": 40, "reasoning_tokens": 10})
        self.assertEqual(first["accepted"], PAIR)
        self.assertIsNone(first["observed"])
        self.assertNotIn("private", repr(first))
        self.host.bind("w3", "t", "new", PAIR)
        self.host.receive("s", usage(totals(120, 86, 50, 15), turn="new"))
        self.assertEqual(self.host.settlement("w3")["usage"]["input_tokens"], 20)
        self.assertEqual(self.host.settlement("w2")["usage"]["input_tokens"], 5)

    def test_thread_acknowledgement_is_scoped_and_leaves_null_effort_unknown(self):
        ack = {"result": {"thread": {"id": "t"}, "model": "gpt-future",
                          "modelProvider": "p", "reasoningEffort": None}}
        self.assertEqual(accepted_settings(ack, "t", provider="p"), dict(PAIR, effort=None))
        for thread, provider in (("other", "p"), ("t", "other")):
            with self.assertRaises(ValueError):
                accepted_settings(ack, thread, provider=provider)

    def test_scope_mismatches_and_unknown_start_do_not_authorise_charges(self):
        self.host.bind("w", "t", "v", PAIR)
        for key, event in (("other", usage(totals())), ("s", usage(totals(), turn="other"))):
            with self.assertRaises(ValueError):
                self.host.receive(key, event)
        with self.assertRaises(ValueError):
            self.host.bind("other", "t", "new", PAIR)
        self.host.receive("s", usage(totals()))
        self.host.receive("s", completed())
        self.assertIsNone(self.host.settlement("w")["usage"])
        with self.assertRaises(ValueError):
            self.host.bind("new", "t", "v", PAIR)

    def test_reroute_does_not_invent_effort_or_overwrite_acknowledgement(self):
        self.host.bind("w", "t", "v", PAIR, accepted=PAIR, fresh=True, aggregate=True)
        reroute = {"method": "model/rerouted", "params": {
            "threadId": "t", "turnId": "v", "fromModel": PAIR["model"],
            "toModel": "another", "reason": "private",
        }}
        self.host.receive("s", reroute)
        report = self.host.report("w")
        self.assertTrue(report["mismatch"])
        self.assertEqual(report["requested"], PAIR)
        self.assertEqual(report["accepted"], PAIR)
        self.assertEqual(report["observed"], {"model": "another", "effort": None})
        self.assertNotIn("private", repr(report))
        self.assertTrue(self.host.settlement("w")["aggregate"])
        self.host.observe("s", "t", "v", PAIR)
        self.assertTrue(self.host.report("w")["mismatch"])
        self.assertTrue(self.host.settlement("w")["mismatch"])

    @unittest.skipUnless(os.name == "posix", "private ledger requires POSIX")
    def test_settlement_replaces_running_usage_and_blocks_after_reroute(self):
        from laneorchestrator.ledger import operate

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / "state"
            reservation = dict(launch_id="w", assignment="a", stage="worker", requested=PAIR)
            self.assertTrue(operate(root, "task", "reserve", reservation)["allowed"])
            self.host.bind("w", "t", "v", PAIR, accepted=PAIR, baseline=totals())
            self.host.receive("s", usage(totals(130, 85, 46, 11)))
            operate(root, "task", "reconcile", self.host.settlement("w"))
            self.host.receive("s", {"method": "model/rerouted", "params": {
                "threadId": "t", "turnId": "v", "fromModel": PAIR["model"], "toModel": "other",
            }})
            self.host.observe("s", "t", "v", PAIR)
            self.host.receive("s", usage(totals(150, 100, 60, 14)))
            self.host.receive("s", completed())
            result = operate(root, "task", "settle", self.host.settlement("w"))
            self.assertEqual(result["observed"]["tokens"], 70)
            retry = dict(reservation, launch_id="next", assignment="b")
            self.assertIn("settings_mismatch", operate(root, "task", "reserve", retry)["stop_reasons"])

    def test_counter_reset_or_lost_event_keeps_future_usage_unknown_until_rebased(self):
        self.host.bind("w", "t", "v", PAIR, fresh=True)
        self.host.receive("s", usage(totals()))
        with self.assertRaises(ValueError):
            self.host.receive("s", usage(totals(95)))
        self.host.receive("s", usage(totals(105)))
        self.host.receive("s", completed(status="interrupted"))
        self.assertEqual(self.host.settlement("w")["status"], "cancelled")
        self.assertIsNone(self.host.settlement("w")["usage"])
        self.host.bind("new", "t", "v2", PAIR)
        self.host.receive("s", usage(totals(120), turn="v2"))
        self.assertIsNone(self.host.settlement("new")["usage"])

    def test_unknown_or_inconsistent_usage_is_never_a_zero_charge(self):
        for index, total in enumerate((totals(90), totals(True, 0), totals(101, 83),
                                       totals(110, 81, 41, 13), {}, {"inputTokens": -1})):
            thread = "t" + str(index)
            self.host.bind(thread, thread, "v", PAIR, baseline=totals())
            with self.subTest(total=total), self.assertRaises(ValueError):
                self.host.receive("s", usage(total, thread=thread))
            self.assertIsNone(self.host.settlement(thread)["usage"])

    def test_unrelated_content_is_ignored_and_binding_evidence_is_copied(self):
        settings = dict(PAIR, effort="low")
        self.host.bind("w", "t", "v", PAIR, accepted=settings, fresh=True)
        settings["effort"] = "high"
        self.assertTrue(self.host.report("w")["mismatch"])
        self.assertEqual(self.host.report("w")["accepted"]["effort"], "low")
        self.assertIsNone(self.host.receive("s", {"method": "item/started", "params": {"text": "private"}}))
        self.assertIsNone(self.host.settlement("w")["usage"])
