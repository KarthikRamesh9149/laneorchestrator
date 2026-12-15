"""Run the skill's default routing contract from a checkout or installation."""

from pathlib import Path
import sys


if __name__ == "__main__":
    # Resolve a linked skill before looking for its package.
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    from laneorchestrator.cli import main

    raise SystemExit(main(["orchestrate", "--v3", *sys.argv[1:]]))
