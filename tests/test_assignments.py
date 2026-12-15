"""Actual binding policy, including every namespaced specialist."""
import unittest

from laneorchestrator.assignments import choose, role_intents, recommendation
from laneorchestrator.catalogue import LEVELS, PREFERENCES
from laneorchestrator.config import DEFAULT_ROLES
from laneorchestrator.models import EffectiveConfig
from laneorchestrator.voltagent import render_pack


MODELS = {m: LEVELS for names in PREFERENCES.values() for m in names}
CURRENT = dict(model="gpt-6.3-astra", effort="medium")
CFG = EffectiveConfig(2, DEFAULT_ROLES, "defaults")
ACTIVE = dict(active=CURRENT, adapt_model=True, adapt_effort=True)


class AssignmentTests(unittest.TestCase):
    def test_worker_effort_depends_on_assignment(self):
        expected = {
            "repeat": ("gpt-6-luna", "high"), "small_ui": ("gpt-6.1-terra", "high"),
            "inspect_ui": ("gpt-6.1-terra", "medium"), "visual_check": ("gpt-6.1-terra", "low"),
            "mechanical": ("gpt-6.2-sol", "low"), "code": ("gpt-6.2-sol", "medium"),
            "integration": ("gpt-6.2-sol", "high"), "diagnosis": ("gpt-6.3-astra", "high"),
            "recovery": ("gpt-6.3-astra", "xhigh"), "critical_review": ("gpt-6.3-astra", "high"),
            "review": ("gpt-6.2-sol", "medium"), "deep": ("gpt-6.3-astra", "max"),
        }
        for work, pair in expected.items():
            self.assertEqual(choose(work, ACTIVE, MODELS, CFG), dict(zip(("model", "effort"), pair)))
            self.assertEqual(choose(work, {"active": CURRENT}, MODELS, CFG), CURRENT)

    def test_each_field_has_its_own_lock(self):
        self.assertEqual(choose("repeat", dict(ACTIVE, adapt_model=False), MODELS, CFG),
                         dict(model="gpt-6.3-astra", effort="high"))
        self.assertEqual(choose("repeat", dict(ACTIVE, adapt_effort=False), MODELS, CFG),
                         dict(model="gpt-6-luna", effort="medium"))
        self.assertEqual(choose("repeat", ACTIVE, MODELS, EffectiveConfig(2, DEFAULT_ROLES, "file", "selected")), CURRENT)
        self.assertEqual(choose("repeat", ACTIVE, MODELS, EffectiveConfig(2, DEFAULT_ROLES, "file", "all-astra")),
                         dict(CURRENT, effort="high"))
        manual = EffectiveConfig(2, DEFAULT_ROLES, "file", "manual")
        self.assertEqual(choose("code", ACTIVE, MODELS, manual), dict(model="gpt-5.6-terra", effort="high"))
        with self.assertRaises(ValueError):
            choose("code", {"active": CURRENT}, MODELS, CFG, override={"model": "gpt-6-luna"})

    def test_no_mode_on_workers_and_no_unsupported_or_missing_substitution(self):
        for effort in ("ultra", "persistent", "unknown"):
            with self.assertRaises(ValueError):
                choose("code", ACTIVE, {**MODELS, "gpt-6.2-sol": [effort]}, CFG, override={"effort": effort})
        with self.assertRaises(ValueError):
            choose("code", ACTIVE, {"gpt-6.1-sol": ["medium"]}, CFG, override={"model": "gpt-6.2-sol"})
        self.assertEqual(choose("code", ACTIVE, {"gpt-6.1-sol": ["medium"]}, CFG)["model"], "gpt-6.1-sol")
        with self.assertRaises(ValueError):
            choose("repeat", ACTIVE, {"gpt-6-luna": ["low"]}, CFG)

    def test_every_profile_is_neutral_and_supports_an_authorised_pair(self):
        roles = role_intents()
        self.assertEqual(len(roles), 176)
        self.assertEqual(sum(roles[n[:-5]] == "read-only" for n in render_pack()), 98)
        for role in roles:
            for model in MODELS:
                for effort in LEVELS:
                    pair = dict(model=model, effort=effort)
                    record = recommendation("diagnosis", role, ACTIVE, MODELS, CFG, override=pair)
                    self.assertEqual(record["settings"], pair)
                    self.assertEqual(record["agent"], role)
                    self.assertFalse(record["runtime_observed"])

    def test_read_only_profiles_never_get_writes(self):
        for role, intent in role_intents().items():
            if intent == "read-only":
                with self.assertRaises(ValueError):
                    recommendation("code", role, ACTIVE, MODELS, CFG, write=True)
        with self.assertRaises(ValueError):
            recommendation("code", "invented", ACTIVE, MODELS, CFG)
