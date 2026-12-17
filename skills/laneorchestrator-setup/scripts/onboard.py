"""Run the installed plugin's onboarding commands from any project directory."""

import json
import sys
from pathlib import Path


FIRST_TASK = [
    "orchestrate", "--v3", "--brief", "--read-only-task", "--known-area",
    "--acceptance-criteria", "--files", "1", "--risk-assessment", "low",
    "--objective", "List the installation steps in README.md.",
    "--json",
]


def check():
    """Project-free Essential check. Only fixed, read-only commands can run."""
    from laneorchestrator.cli import build_parser, dispatch
    from laneorchestrator.diagnostics import command_result, error_result, render_json

    parser = build_parser()
    checks = {}
    results = []
    for step in (["version"], ["doctor", "--essential"], ["status", "--essential"],
                 ["activate", "status"], ["activate", "preview", "--tier", "essential"], FIRST_TASK):
        result = dispatch(parser.parse_args(step))
        for item in result.diagnostics:
            bucket = checks.setdefault(item.level.value, [])
            if item.code not in bucket:
                bucket.append(item.code)
        if not result.ok:
            codes = [entry["code"] for entry in result.errors] + checks.get("FAIL", [])
            print(render_json(error_result("check", "CHECK_FAILED",
                                           "Inspect " + " ".join(step[:2]) + " (" + ", ".join(codes) + ")")))
            return 1
        if step[0] == "doctor" and "CAPABILITY_DISCOVERY" not in checks.get("PASS", []):
            return unavailable()
        results.append(result.data)
    version, _, state, inventory, preview, example = results
    if (version["package_version"] != version["manifest_version"] or preview["change_count"] != 0
            or preview["approval_required"] is not False or example["summary"]["path"] != "investigate"
            or "no edits" not in example["summary"]["checks"]):
        print(render_json(error_result("check", "CHECK_FAILED", "Inspect package and Essential settings")))
        return 1
    counts = {k: inventory.get(k) for k in ("installed", "missing", "conflicts", "legacy", "host_loaded")}
    counts["available"] = inventory["agent_count"]
    for key in ("legacy_mcp_ids", "legacy_model_pinned_ids"):
        counts[key[:-4]] = len(inventory[key]) if key in inventory else None
    data = dict(version=version["package_version"], manifest=version["manifest_version"],
                python=".".join(map(str, sys.version_info[:3])), platform=sys.platform,
                checks=checks, settings=state["config_source"], controls=state["managed_profile_state"],
                specialists=counts, changes=0, example=example["summary"])
    print(render_json(command_result("check", data=data)))
    return 0


def unavailable():
    # A damaged installation may be missing even the diagnostic renderer.
    print(json.dumps(dict(command="check", schema_version=1, ok=False, data={}, diagnostics=[],
                          errors=[dict(code="PACKAGE_UNAVAILABLE",
                                       message="Essential checks could not finish. Verify the installed package.")])))
    return 3


def main():
    if sys.version_info < (3, 9):
        raise SystemExit("LaneOrchestrator needs Python 3.9 or later. Use a supported local interpreter.")
    if not sys.flags.isolated:
        raise SystemExit("Run this helper with python3 -IB to isolate it from project imports.")
    sys.dont_write_bytecode = True
    root = Path(__file__).resolve().parents[3]
    package = root / "laneorchestrator"
    required = (root / "plugin.json", package / "__init__.py", package / "cli.py", package / "activation.py")
    if sys.argv[1:] == ["check", "--json"]:
        main_skill = root / "skills" / "laneorchestrator"
        required += (main_skill / "SKILL.md", main_skill / "scripts" / "orchestrate.py",
                     root / "skills" / "laneorchestrator-setup" / "SKILL.md")
    if package.is_symlink() or any(path.is_symlink() or not path.is_file() for path in required):
        if sys.argv[1:] == ["check", "--json"]:
            return unavailable()
        raise SystemExit("The installed LaneOrchestrator package is incomplete. Check the plugin installation.")
    arguments = sys.argv[1:] or ["activate", "status", "--json"]
    if arguments == ["first-task"]:
        arguments = FIRST_TASK
    elif arguments[0] == "check":
        if arguments != ["check", "--json"]:
            raise SystemExit("Use check --json without additional options.")
    elif arguments[0] not in ("activate", "doctor", "status", "version", "policy"):
        raise SystemExit("Choose check, version, doctor, status, policy, activate or first-task.")
    sys.path.insert(0, str(root))
    if arguments == ["check", "--json"]:
        try:
            return check()
        except Exception:
            return unavailable()
    try:
        from laneorchestrator.cli import main as run_cli
    except (ImportError, OSError, SyntaxError):
        raise SystemExit("Check the installed LaneOrchestrator package.") from None
    return run_cli(arguments)


if __name__ == "__main__":
    raise SystemExit(main())
