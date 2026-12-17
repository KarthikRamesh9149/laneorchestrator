from __future__ import annotations

import json
import re
import unittest
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_NAME = "laneorchestrator"
PLUGIN_VERSION = "0.6.4"
PLUGIN_SKILLS = ["laneorchestrator", "laneorchestrator-setup"]
README_COMMANDS = (
    "codex plugin marketplace add .",
    "codex plugin add laneorchestrator@laneorchestrator",
)
PLUGIN_DEFAULT_PROMPTS = (
    "Use $laneorchestrator to fix a typo in my README and verify the edit.",
    "Use $laneorchestrator to plan a database migration and identify what needs independent review.",
    "Use $laneorchestrator to check whether two coding tasks can run in parallel within my budget.",
)


def _repository_path(value: object) -> bool:
    """Return whether a manifest component path stays inside this repository."""
    if not isinstance(value, str) or not value or "\\" in value:
        return False
    if value.startswith(("/", "//")) or re.match(r"^[A-Za-z]:", value):
        return False
    parts = PurePosixPath(value).parts
    if any(part in (".", "..") for part in parts):
        return False
    candidate = (ROOT / value).resolve(strict=False)
    try:
        candidate.relative_to(ROOT.resolve())
    except ValueError:
        return False
    return not (ROOT / value).is_symlink()


class PluginManifestTests(unittest.TestCase):
    def load_json(self, relative: str) -> dict[str, Any]:
        return json.loads((ROOT / relative).read_text(encoding="utf-8"))

    def test_marketplace_resolves_one_repository_local_plugin(self) -> None:
        marketplace = self.load_json(".agents/plugins/marketplace.json")
        self.assertEqual(marketplace["name"], PLUGIN_NAME)
        self.assertEqual(len(marketplace["plugins"]), 1)
        plugin = marketplace["plugins"][0]
        self.assertEqual(plugin["name"], PLUGIN_NAME)
        self.assertEqual(plugin["source"], {"path": ".", "source": "local"})
        manifest = self.load_json("plugin.json")
        self.assertEqual(manifest["version"], PLUGIN_VERSION)

    def test_manifests_have_matching_release_identity_and_schema(self) -> None:
        public = self.load_json("plugin.json")
        compatibility = self.load_json(".codex-plugin/plugin.json")
        self.assertEqual(public["$schema"], "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json")
        self.assertEqual(public["name"], PLUGIN_NAME)
        self.assertEqual(compatibility["name"], PLUGIN_NAME)
        self.assertEqual(public["version"], PLUGIN_VERSION)
        self.assertEqual(compatibility["version"], PLUGIN_VERSION)
        self.assertEqual(public["repository"], "https://github.com/KarthikRamesh9149/laneorchestrator")
        self.assertEqual(compatibility["repository"], public["repository"])

    def test_inline_extension_is_complete_without_merging_fallback_fields(self) -> None:
        public = self.load_json("plugin.json")
        compatibility = self.load_json(".codex-plugin/plugin.json")
        self.assertEqual(set(public), {
            "$schema", "author", "description", "extensions", "homepage", "keywords", "license",
            "name", "repository", "version",
        })
        for key in set(public) - {"$schema", "extensions"}:
            self.assertEqual(public[key], compatibility[key], key)
        extension = public["extensions"]["com.openai"]
        self.assertEqual(set(extension), {"requires_local_executor", "onboardingSkill", "interface"})
        self.assertIs(extension["requires_local_executor"], True)
        self.assertIs(compatibility["requires_local_executor"], True)
        self.assertEqual(extension["interface"], compatibility["interface"])
        onboarding = "./skills/laneorchestrator-setup/SKILL.md"
        self.assertEqual(extension["onboardingSkill"], onboarding)
        self.assertEqual(compatibility["extensions"]["com.openai"], {"onboardingSkill": onboarding})
        self.assertTrue((ROOT / onboarding).is_file())
        ui = extension["interface"]
        self.assertEqual(ui["developerName"], "Karthik Ramesh")
        self.assertEqual(ui["category"], "Developer Tools")
        self.assertLessEqual(len(ui["displayName"]), 30)
        self.assertLessEqual(len(ui["shortDescription"]), 30)
        self.assertEqual(ui["websiteURL"], public["homepage"])
        for key, document in (
            ("privacyPolicyURL", "PRIVACY.md"), ("termsOfServiceURL", "TERMS.md"), ("supportURL", "SUPPORT.md"),
        ):
            self.assertEqual(ui[key], public["repository"] + "/blob/main/" + document)
            self.assertTrue((ROOT / document).is_file())
        for key in ("logo", "logoDark", "composerIcon", "composerIconDark"):
            self.assertTrue(_repository_path(ui[key]))
            self.assertTrue((ROOT / ui[key]).is_file())

    def test_plugin_starter_prompts_explicitly_invoke_the_skill(self) -> None:
        manifest = self.load_json(".codex-plugin/plugin.json")
        prompts = manifest["interface"]["defaultPrompt"]
        self.assertEqual(tuple(prompts), PLUGIN_DEFAULT_PROMPTS)
        self.assertLessEqual(len(prompts), 3)
        self.assertTrue(all(len(prompt) <= 128 for prompt in prompts))

    def test_component_declarations_are_unique_and_contained(self) -> None:
        manifest = self.load_json(".codex-plugin/plugin.json")
        self.assertEqual(manifest["skills"], "./skills/")
        self.assertTrue(_repository_path(manifest["skills"]))
        skills = sorted((ROOT / "skills").glob("*/SKILL.md"))
        agents = sorted((ROOT / "skills").glob("*/agents/openai.yaml"))
        self.assertEqual([path.parent.name for path in skills], PLUGIN_SKILLS)
        self.assertEqual([path.parent.parent.name for path in agents], PLUGIN_SKILLS)
        self.assertEqual(len(skills), len({path.resolve() for path in skills}))
        self.assertEqual(len(agents), len({path.resolve() for path in agents}))
        self.assertTrue(all(not path.is_symlink() for path in (*skills, *agents)))

    def test_declared_paths_reject_escape_and_platform_specific_forms(self) -> None:
        for invalid in ("", "/tmp/plugin", "//server/share", "C:/plugin", "C:\\\\plugin", "..", "../skills", "skills/../agents", "skills\\agents"):
            with self.subTest(path=invalid):
                self.assertFalse(_repository_path(invalid))
        self.assertTrue(_repository_path("skills/laneorchestrator"))

    def test_no_manifest_declares_an_absolute_or_external_component_path(self) -> None:
        for relative in ("plugin.json", ".codex-plugin/plugin.json"):
            manifest = self.load_json(relative)
            for key in ("skills", "apps", "mcpServers", "hooks"):
                if key in manifest and isinstance(manifest[key], str):
                    with self.subTest(manifest=relative, key=key):
                        self.assertTrue(_repository_path(manifest[key]))
        marketplace = self.load_json(".agents/plugins/marketplace.json")
        source = marketplace["plugins"][0]["source"]
        self.assertEqual(source["source"], "local")
        self.assertEqual(source["path"], ".")

    def test_skill_documents_exact_public_commands_and_safe_first_run(self) -> None:
        skill = (ROOT / "skills/laneorchestrator/SKILL.md").read_text(encoding="utf-8")
        lifecycle = (ROOT / "skills/laneorchestrator/references/lifecycle.md").read_text(encoding="utf-8")
        self.assertIn("python3 -m laneorchestrator doctor --json", skill)
        self.assertIn("[lifecycle.md](references/lifecycle.md)", skill)
        self.assertIn("profiles install preview --json", lifecycle)
        self.assertIn("profiles install apply --token <bound-token> --approval approve:<approval-digest> --json", lifecycle)
        self.assertIn("voltagent install preview --json", lifecycle)
        self.assertIn("voltagent install apply --token <bound-token> --approval approve:<approval-digest> --json", lifecycle)
        self.assertIn("exact reviewed preview", lifecycle)
        self.assertIn("Never pipe a confirmation", lifecycle)
        self.assertIn("root as the working directory", skill)
        self.assertIn("Unknown scope means investigate first", skill)
        self.assertIn("Do not reread SKILL.md", skill)
        self.assertIn("Verify the integrated diff", skill)
        self.assertIn("An Astra implementer cannot approve its own work", skill)
        self.assertIn("Ordinary use does not create project metadata directories", skill)

    def test_helper_path_is_relative_to_the_active_skill_and_git_is_optional(self) -> None:
        base = ROOT / "skills/laneorchestrator"
        skill = (base / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("`<skill>` is the installed directory containing this SKILL.md", skill)
        self.assertIn("only inside a Git worktree", skill)
        self.assertIn("compare file bytes", skill)
        self.assertEqual(skill.count('"<skill>/scripts/orchestrate.py"'), 2)
        self.assertTrue((base / "scripts/orchestrate.py").is_file())

    def test_readme_uses_only_the_supported_marketplace_and_token_flow(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(README_COMMANDS[0], readme)
        self.assertIn(README_COMMANDS[1], readme)
        self.assertNotIn("--ref main", readme)
        self.assertNotIn("sh scripts/install-agents.sh", readme)
        self.assertIn("doctor --json", (ROOT / "docs/getting-started.md").read_text(encoding="utf-8"))
        self.assertIn("preview", readme)
        self.assertIn("bound token", readme)
        self.assertIn("172 specialists", readme)
        self.assertIn("Plugin removal", readme)


if __name__ == "__main__":
    unittest.main()
