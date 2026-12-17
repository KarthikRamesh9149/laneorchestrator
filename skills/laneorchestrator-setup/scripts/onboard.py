"""Run the installed plugin's onboarding commands from any project directory."""

import sys
from pathlib import Path


def main():
    if sys.version_info < (3, 9):
        raise SystemExit("LaneOrchestrator needs Python 3.9 or later. Use a supported local interpreter.")
    if not sys.flags.isolated:
        raise SystemExit("Run this helper with python3 -IB to isolate it from project imports.")
    sys.dont_write_bytecode = True
    root = Path(__file__).resolve().parents[3]
    package = root / "laneorchestrator"
    required = (root / "plugin.json", package / "__init__.py", package / "cli.py", package / "activation.py")
    if package.is_symlink() or any(path.is_symlink() or not path.is_file() for path in required):
        raise SystemExit("The installed LaneOrchestrator package is incomplete. Check the plugin installation.")
    arguments = sys.argv[1:] or ["activate", "status", "--json"]
    if arguments == ["first-task"]:
        arguments = [
            "orchestrate", "--v3", "--brief", "--read-only-task", "--known-area",
            "--acceptance-criteria", "--files", "1", "--risk-assessment", "low",
            "--objective", "Check one README for unclear installation instructions without changing files.",
            "--json",
        ]
    elif arguments[0] not in ("activate", "doctor", "status", "version", "policy"):
        raise SystemExit("Choose version, doctor, status, policy, activate or first-task.")
    sys.path.insert(0, str(root))
    from laneorchestrator.cli import main as run_cli

    return run_cli(arguments)


if __name__ == "__main__":
    raise SystemExit(main())
