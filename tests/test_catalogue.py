import unittest

from laneorchestrator.adaptive import validate_host_models, validate_selection
from laneorchestrator.config import validate_config_payload


LEVELS = ["low", "medium", "high", "xhigh", "max"]
MODELS = {
    "gpt-6.3-astra": LEVELS + ["ultra", "persistent"],
    "gpt-6.2-astra": LEVELS + ["ultra"],
    "gpt-6.2-sol": LEVELS + ["ultra"],
    "gpt-6.1-terra": LEVELS + ["ultra"],
    "gpt-6-luna": LEVELS,
}


class CatalogTests(unittest.TestCase):
    def test_visible_versions_are_eligible_for_their_family(self):
        for name, kind, preset in [
            ("gpt-6.3-astra", "review", "all-astra"),
            ("gpt-6.2-astra", "demanding", "all-astra"),
            ("gpt-6.2-sol", "routine", "astra-adaptive"),
            ("gpt-6.1-terra", "small", "astra-adaptive"),
            ("gpt-6-luna", "small", "astra-adaptive"),
            ("gpt-7.1-sol", "routine", "astra-adaptive"),
        ]:
            decision = {"model": name, "reasoning_effort": "high", "reason": "Inspected scope"}
            self.assertEqual(validate_selection(decision, {**MODELS, name: ["high"]},
                                                task_kind=kind, preset=preset), decision)
        for name in ("other-astra", "gpt-6.3-astra-test", "gpt-6x3-astra"):
            with self.assertRaises(ValueError):
                validate_selection(dict(decision, model=name), {name: ["high"]},
                                   task_kind="review", preset="all-astra")

    def test_new_options_do_not_disable_other_pairs(self):
        host = validate_host_models({**MODELS, "future": ["high", "ultradeep"]})
        self.assertIn("persistent", host["gpt-6.3-astra"])
        self.assertEqual(tuple(host["future"]), ("high",))
        with self.assertRaises(ValueError):
            validate_selection({"model": "future", "reasoning_effort": "ultradeep", "reason": "new"},
                               host, task_kind="routine", user_override=True)
        for invalid in (["high", "high"], ["high", {}], ["high", "weird\n"], ["high", ""]):
            with self.assertRaises(ValueError):
                validate_host_models({"future": invalid})

    def test_unknown_models_are_not_automatically_promoted(self):
        from laneorchestrator.catalogue import resolve_family
        host = {**MODELS, "gpt-8.9-astra": ["medium"], "gpt-6.1-sol": ["max"]}
        self.assertEqual(resolve_family(host, "astra", "medium"), "gpt-6.3-astra")
        self.assertIsNone(resolve_family({"gpt-8.9-astra": ["medium"]}, "astra", "medium"))
        self.assertEqual(resolve_family({"gpt-6.1-sol": ["max"]}, "sol", "max"), "gpt-6.1-sol")
        self.assertIsNone(resolve_family(host, "luna", "ultra"))

    def test_selected_preset_is_explicit_and_legacy_select_cannot_bypass_it(self):
        cfg = validate_config_payload({"schema_version": 2, "roles": {}, "preset": "selected"})
        self.assertEqual(cfg.preset, "selected")
        with self.assertRaisesRegex(ValueError, "active"):
            validate_selection({"model": "gpt-6-luna", "reasoning_effort": "high", "reason": "test"},
                               MODELS, task_kind="small", preset="selected")
