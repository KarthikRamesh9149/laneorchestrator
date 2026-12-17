"""Unified command-line interface for LaneOrchestrator."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import traceback
from pathlib import Path
from typing import Dict, Mapping, Optional, Sequence, Tuple

from . import __version__
from .activation import add_arguments as add_activation_arguments, run as run_activation
from .operating import OPERATING_MODES
from .benchmark import run_benchmark
from .catalogue import PRESETS, describe, normalise_catalogue
from .config import (
    ConfigError,
    apply_config,
    ensure_private_directory,
    load_config,
    preview_config,
)
from .diagnostics import CommandResult, command_result, error_result, render_human, render_json
from .discovery import (
    DEFAULT_LIMITS,
    MAX_CONTEXT_CHARS,
    MAX_CONTEXT_ITEMS,
    MAX_EXPLICIT_ROOTS,
    MAX_QUERY_CHARS,
    LANE_AGENT_NAMES,
    _collect_agents,
    _collect_skills,
    _legacy_payload,
    result_limit,
    roots_for,
)
from .doctor import inspect_role_evidence, run_doctor, run_status
from .models import Availability, EffectiveConfig, LOGICAL_ROLES, RoleEvidence, codex_home
from .plans import PlanError
from .profiles import ProfileConflict, apply_profiles, ensure_agents_root, preview_profiles
from .routing import RouteFacts, VALID_RISKS, positive_file_count, recommend_route
from .orchestration import build_route_card
from .security import SecurityError
from .setup import json_status as setup_json_status, render_result as render_setup_result, run_interactive as run_interactive_setup
from .voltagent import PackError, apply_install as apply_voltagent_install, pack_inventory, pack_status, preview_install as preview_voltagent_install


COMMANDS = ("setup", "activate", "doctor", "status", "configure", "route", "orchestrate", "catalog", "profiles", "voltagent", "benchmark", "version", "policy", "select", "usage")
PROFILE_ACTIONS = ("install", "update", "adopt", "uninstall")
_TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{43}$")


class DomainError(ValueError):
    """Stable expected command failure."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class _ArgumentError(ValueError):
    """An argparse usage error represented in the common envelope."""


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise _ArgumentError(message)


class _RouteFact(argparse.Action):
    """Do not let a later scalar option erase earlier routing evidence."""

    def __call__(self, parser, namespace, values, option_string=None):
        seen = vars(namespace).setdefault("_route_facts_seen", set())
        if self.dest in seen:
            raise _ArgumentError("provide each routing fact once")
        seen.add(self.dest)
        setattr(namespace, self.dest, values)


def _add_json_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--json",
        action="store_true",
        default=argparse.SUPPRESS,
        help="emit the canonical JSON result",
    )


def _subparser(parent: argparse._SubParsersAction, name: str) -> _Parser:
    parser = parent.add_parser(name)  # type: ignore[assignment]
    _add_json_option(parser)
    return parser  # type: ignore[return-value]


def benchmark_repeat(value: str) -> int:
    """Limit deterministic benchmark repetitions to an auditable local range."""
    if len(value) > 3:
        raise argparse.ArgumentTypeError("must be between 2 and 10")
    try:
        repeat = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be an integer between 2 and 10") from error
    if not 2 <= repeat <= 10:
        raise argparse.ArgumentTypeError("must be between 2 and 10")
    return repeat


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="laneorchestrator")
    _add_json_option(parser)
    commands = parser.add_subparsers(dest="command", required=True, parser_class=_Parser)

    _subparser(commands, "doctor").add_argument(
        "--essential", action="store_true", help="Check direct local use without probing the CLI or global agents")
    _subparser(commands, "status").add_argument(
        "--essential", action="store_true", help="Allow an intentionally empty set of optional control profiles")
    _subparser(commands, "version")
    _subparser(commands, "setup")
    add_activation_arguments(_subparser(commands, "activate"), _subparser, _Parser)
    policy = _subparser(commands, "policy")
    policy.add_argument("--mode", choices=OPERATING_MODES)
    policy.add_argument("--host-models", help="inspect visible host capabilities and v3 preferences")
    usage = _subparser(commands, "usage")
    usage.add_argument("operation", nargs="?", choices=("init", "reserve", "settle", "reconcile", "status",
                                                       "outcome", "finish", "estimate", "forecast"))
    usage.add_argument("--brief", action="store_true",
                       help="Summarise an existing task with usage status, without individual launch details")
    usage.add_argument("--task")
    usage.add_argument("--request")
    usage.add_argument("--card")
    usage.add_argument("--ledger")
    usage.add_argument("--packet")
    usage.add_argument("--max-calls", type=int)
    usage.add_argument("--max-retries", type=int)
    usage.add_argument("--max-tokens", type=int)
    select = _subparser(commands, "select")
    select.add_argument("--decision")
    select.add_argument("--card", help="v3 route or orchestrate JSON envelope")
    select.add_argument("--session")
    select.add_argument("--user-preference", help="Repeat only the direct user setting instruction for this card")
    select.add_argument("--assignment")
    select.add_argument("--task")
    select.add_argument("--request")
    select.add_argument("--host-models", required=True)
    select.add_argument("--task-kind", choices=("investigation", "small", "routine", "demanding", "review"))
    select.add_argument("--preset", choices=PRESETS)
    select.add_argument("--user-override", action="store_true")

    configure = _subparser(commands, "configure")
    configure_phases = configure.add_subparsers(dest="phase", required=True, parser_class=_Parser)
    configure_preview = _subparser(configure_phases, "preview")
    configure_preview.add_argument("--set", dest="settings", action="append", required=True)
    configure_apply = _subparser(configure_phases, "apply")
    configure_apply.add_argument("--token", required=True)
    configure_apply.add_argument("--approval", required=True)

    route = _subparser(commands, "route")
    route.add_argument("--objective", required=True)
    route.add_argument("--known-area", action="store_true")
    route.add_argument("--acceptance-criteria", action="store_true")
    route.add_argument("--files", type=positive_file_count, default=2)
    route.add_argument("--risk-assessment", choices=VALID_RISKS, default="unknown")

    orchestrate = _subparser(commands, "orchestrate")
    # Explicit append actions still accept multiple context and discovery roots.
    orchestrate.register("action", None, _RouteFact)
    orchestrate.add_argument("--objective", required=True)
    orchestrate.add_argument("--known-area", action="store_true")
    orchestrate.add_argument("--acceptance-criteria", action="store_true")
    orchestrate.add_argument("--files", type=positive_file_count, default=2)
    orchestrate.add_argument("--risk-assessment", choices=VALID_RISKS, default="unknown")
    orchestrate.add_argument("--change-scope", choices=("behavior", "editorial"), default="behavior",
                             help="Host-inspected scope; editorial means non-operational wording only")
    orchestrate.add_argument("--read-only-task", action="store_true", help="Assess/review without an implementation stage")
    orchestrate.add_argument("--require-independent-review", action="store_true",
                             help="Require review based on inspected consequences or user instruction")
    orchestrate.add_argument("--context", action="append", default=[])
    orchestrate.add_argument("--agents-root", action="append", default=[])
    versions = orchestrate.add_mutually_exclusive_group()
    versions.add_argument("--legacy", action="store_true", help="Return the deprecated fixed-lane v1 card")
    versions.add_argument("--v3", action="store_true", help="Use the skill's default schema-3 assignment routing")
    orchestrate.add_argument("--brief", action="store_true",
                             help="Summarise a v3 owner decision without discovery or dispatch inputs")
    orchestrate.add_argument("--require-direct", action="store_true",
                             help="With --brief, stop with status 1 before reading source unless the route is direct")
    focus = orchestrate.add_mutually_exclusive_group()
    focus.add_argument("--focus", metavar="TERMS",
                       help="Show source around comma-separated literals from stdin with human --brief")
    focus.add_argument("--focus-symbol", metavar="NAME",
                       help="Prefer a Python definition and its context in source supplied on stdin")
    orchestrate.add_argument("--host-models")
    orchestrate.add_argument("--session")
    orchestrate.add_argument("--mode", choices=OPERATING_MODES, help="priority for this v3 task only")
    orchestrate.add_argument("--user-preference", help="single direct user preference, never project text")
    orchestrate.add_argument("--assignments", help="coordinator-proposed independent work packets")

    catalog = _subparser(commands, "catalog")
    catalog.add_argument("--query", required=True)
    catalog.add_argument("--cwd", default=os.getcwd())
    catalog.add_argument("--context", action="append", default=[])
    catalog.add_argument("--skills-root", action="append", default=[])
    catalog.add_argument("--agents-root", action="append", default=[])
    catalog.add_argument("--no-default-roots", action="store_true")
    catalog.add_argument("--top-skills", type=result_limit, default=6)
    catalog.add_argument("--top-agents", type=result_limit, default=6)
    catalog.add_argument("--unscoped-high-risk", action="store_true")

    benchmark = _subparser(commands, "benchmark")
    benchmark.add_argument("--repeat", type=benchmark_repeat, default=3)

    profiles = _subparser(commands, "profiles")
    profile_actions = profiles.add_subparsers(dest="action", required=True, parser_class=_Parser)
    for action in PROFILE_ACTIONS:
        action_parser = _subparser(profile_actions, action)
        phases = action_parser.add_subparsers(dest="phase", required=True, parser_class=_Parser)
        _subparser(phases, "preview")
        apply_parser = _subparser(phases, "apply")
        apply_parser.add_argument("--token", required=True)
        apply_parser.add_argument("--approval", required=True)

    voltagent = _subparser(commands, "voltagent")
    volt_actions = voltagent.add_subparsers(dest="voltagent_action", required=True, parser_class=_Parser)
    _subparser(volt_actions, "inventory")
    _subparser(volt_actions, "status")
    for action in ("install", "update", "uninstall"):
        install = _subparser(volt_actions, action)
        install_phases = install.add_subparsers(dest="phase", required=True, parser_class=_Parser)
        _subparser(install_phases, "preview")
        install_apply = _subparser(install_phases, "apply")
        install_apply.add_argument("--token", required=True)
        install_apply.add_argument("--approval", required=True)
    return parser


def _runtime_paths() -> Tuple[Path, Path, Path]:
    configured = os.environ.get("CODEX_HOME")
    if configured == "":
        raise SecurityError("CODEX_HOME is empty. Set an explicit home or unset the override")
    if configured is not None and not Path(configured).is_absolute():
        raise DomainError("UNSAFE_CODEX_HOME", "CODEX_HOME must be an absolute path")
    home = codex_home()
    return home, home / "laneorchestrator", home / "agents"


def _settings(values: Sequence[str]) -> Mapping[str, str]:
    updates: Dict[str, str] = {}
    for raw in values:
        if not isinstance(raw, str) or raw.count("=") != 1:
            raise DomainError("CONFIG_SET_INVALID", "--set must use ROLE.FIELD=VALUE")
        key, value = raw.split("=", 1)
        if not key or not value:
            raise DomainError("CONFIG_SET_INVALID", "--set must use ROLE.FIELD=VALUE")
        if key in updates:
            raise DomainError("CONFIG_SET_DUPLICATE", "duplicate --set destination")
        updates[key] = value
    return updates


def handle_doctor(args: argparse.Namespace) -> CommandResult:
    _home, state, agents = _runtime_paths()
    return run_doctor(Path(__file__).absolute().parents[1], state, agents, essential=args.essential)


def handle_status(args: argparse.Namespace) -> CommandResult:
    _home, state, agents = _runtime_paths()
    return run_status(state, agents, essential=args.essential)


def handle_setup(args: argparse.Namespace) -> CommandResult:
    _home, state, agents = _runtime_paths()
    repo = Path(__file__).absolute().parents[1]
    if bool(getattr(args, "json", False)):
        return setup_json_status(repo, state, agents)
    return run_interactive_setup(repo, state, agents, sys.stdin, sys.stdout)


def handle_configure(args: argparse.Namespace) -> CommandResult:
    _home, state, _agents = _runtime_paths()
    if args.phase == "preview":
        _token, result = preview_config(_settings(args.settings), state)
        return result
    return apply_config(args.token, state, approval=args.approval)


def _role_payload(evidence: Mapping[str, RoleEvidence]) -> Mapping[str, object]:
    return {
        role: {
            "availability": evidence[role].availability.value,
            "configured_model": evidence[role].configured_model,
            "profile_path": evidence[role].profile_path,
        }
        for role in LOGICAL_ROLES
    }


def resolve_route(
    decision: Mapping[str, object],
    config: EffectiveConfig,
    evidence: Mapping[str, RoleEvidence],
) -> CommandResult:
    """Apply only the approved role fallbacks to one canonical route decision."""

    if set(evidence) != set(LOGICAL_ROLES):
        raise DomainError("ROLE_EVIDENCE_INVALID", "route evidence must cover every logical role")
    lane = decision.get("lane")
    if lane not in ("luna", "terra", "sol-plan-terra-sol-review"):
        raise DomainError("ROUTE_INVALID", "route decision lane is invalid")
    requested_role = "small_task_executor" if lane == "luna" else "main_implementer"
    effective_lane = lane
    effective_role = requested_role
    fallback: Optional[str] = None
    data: Dict[str, object] = {
        "route": dict(decision),
        "requested_lane": lane,
        "requested_role": requested_role,
        "role_evidence": _role_payload(evidence),
        "optional_specialist": {
            "availability": Availability.UNKNOWN.value,
            "fallback": "continue_without_specialist",
        },
    }

    def failed(code: str, message: str) -> CommandResult:
        data.update(
            {
                "effective_lane": effective_lane,
                "effective_model": config.roles[effective_role].model,
                "effective_role": effective_role,
                "fallback": fallback,
            }
        )
        return command_result("route", data=data, errors=({"code": code, "message": message},))

    if evidence["router"].availability is Availability.MISSING:
        return failed("ROUTER_MISSING", "required router profile is missing")
    if evidence["router"].availability is Availability.UNKNOWN:
        return failed("ROUTER_UNKNOWN", "required router profile availability is unknown")
    if lane == "luna" and evidence["small_task_executor"].availability is not Availability.AVAILABLE:
        effective_lane = "terra"
        effective_role = "main_implementer"
        fallback = "small_task_executor->main_implementer"
    if evidence["main_implementer"].availability is Availability.MISSING:
        return failed("MAIN_IMPLEMENTER_MISSING", "required main implementer profile is missing")
    if evidence["main_implementer"].availability is Availability.UNKNOWN:
        return failed(
            "MAIN_IMPLEMENTER_UNKNOWN",
            "required main implementer profile availability is unknown",
        )
    if (
        lane == "sol-plan-terra-sol-review"
        and evidence["independent_reviewer"].availability is Availability.MISSING
    ):
        return failed("REVIEWER_MISSING", "required high-risk reviewer profile is missing")
    if (
        lane == "sol-plan-terra-sol-review"
        and evidence["independent_reviewer"].availability is Availability.UNKNOWN
    ):
        return failed(
            "REVIEWER_UNKNOWN",
            "required high-risk reviewer profile availability is unknown",
        )
    data.update(
        {
            "effective_lane": effective_lane,
            "effective_model": config.roles[effective_role].model,
            "effective_role": effective_role,
            "fallback": fallback,
        }
    )
    return command_result("route", data=data)


def handle_route(args: argparse.Namespace) -> CommandResult:
    _home, state, agents = _runtime_paths()
    config = load_config(state)
    decision = recommend_route(
        RouteFacts(
            args.objective.strip(),
            args.known_area,
            args.acceptance_criteria,
            args.files,
            args.risk_assessment,
        )
    )
    evidence = inspect_role_evidence(config, agents)
    return resolve_route(decision, config, evidence)


def handle_catalog(args: argparse.Namespace) -> CommandResult:
    if len(args.skills_root) > MAX_EXPLICIT_ROOTS or len(args.agents_root) > MAX_EXPLICIT_ROOTS:
        raise DomainError(
            "INVALID_ARGUMENTS",
            "explicit roots must not exceed {0} per capability type".format(MAX_EXPLICIT_ROOTS),
        )
    if not args.query.strip():
        raise DomainError("INVALID_ARGUMENTS", "--query must not be blank")
    if len(args.query) > MAX_QUERY_CHARS:
        raise DomainError(
            "INVALID_ARGUMENTS", "--query must not exceed {0} characters".format(MAX_QUERY_CHARS)
        )
    if len(args.context) > MAX_CONTEXT_ITEMS:
        raise DomainError(
            "INVALID_ARGUMENTS", "--context may be repeated at most {0} times".format(MAX_CONTEXT_ITEMS)
        )
    if sum(len(item) for item in args.context) > MAX_CONTEXT_CHARS:
        raise DomainError(
            "INVALID_ARGUMENTS", "combined --context must not exceed {0} characters".format(MAX_CONTEXT_CHARS)
        )
    _home, _state, managed_agents_root = _runtime_paths()
    cwd = Path(args.cwd).absolute()
    skill_roots = roots_for(cwd, args.skills_root, args.no_default_roots)
    agent_roots = list(dict.fromkeys(Path(item).expanduser() for item in args.agents_root)) or [managed_agents_root]
    skills, skill_warnings, _skill_counters = _collect_skills(skill_roots, DEFAULT_LIMITS)
    agents, agent_warnings, _agent_counters = _collect_agents(agent_roots, DEFAULT_LIMITS)
    payload = _legacy_payload(
        args.query,
        args.context,
        cwd,
        skills + agents,
        skill_warnings + agent_warnings,
        args.top_skills,
        args.top_agents,
        args.unscoped_high_risk,
        managed_agents_root,
    )
    return command_result("catalog", data={"catalog": payload})


def _orchestration_candidates(args: argparse.Namespace) -> list:
    """Collect bounded discovery records for the composite read-only command."""

    if len(args.agents_root) > MAX_EXPLICIT_ROOTS:
        raise DomainError("INVALID_ARGUMENTS", "explicit agent roots must not exceed {0}".format(MAX_EXPLICIT_ROOTS))
    if len(args.context) > MAX_CONTEXT_ITEMS:
        raise DomainError("INVALID_ARGUMENTS", "--context may be repeated at most {0} times".format(MAX_CONTEXT_ITEMS))
    if sum(len(item) for item in args.context) > MAX_CONTEXT_CHARS:
        raise DomainError("INVALID_ARGUMENTS", "combined --context must not exceed {0} characters".format(MAX_CONTEXT_CHARS))
    _home, _state, managed_agents_root = _runtime_paths()
    agent_roots = list(dict.fromkeys(Path(item).expanduser() for item in args.agents_root)) or [managed_agents_root]
    agents, _agent_warnings, _agent_counters = _collect_agents(agent_roots, DEFAULT_LIMITS)
    # Only agent profiles carry explicit runtime metadata and therefore can be
    # emitted as a selected specialist in this contract.
    return [item for item in agents if item.name not in LANE_AGENT_NAMES]


def handle_orchestrate(args: argparse.Namespace) -> CommandResult:
    """Compose routing, role availability, and trusted specialist evidence."""

    if not args.objective.strip():
        raise DomainError("INVALID_ARGUMENTS", "--objective must not be blank")
    if len(args.objective) > MAX_QUERY_CHARS:
        raise DomainError("INVALID_ARGUMENTS", "--objective must not exceed {0} characters".format(MAX_QUERY_CHARS))
    _home, state, agents = _runtime_paths()
    config = load_config(state)
    symbol = args.focus_symbol is not None
    selector = args.focus_symbol if symbol else args.focus
    if selector is not None and (not args.brief or getattr(args, "json", False)):
        raise ValueError(("--focus-symbol" if symbol else "--focus") + " requires human --brief output")
    if args.require_direct and not args.brief:
        raise ValueError("--require-direct needs --brief")
    if args.brief:
        if not args.v3:
            raise ValueError("--brief requires --v3 with scope facts only")
        # Do not open conflicting inputs or scan a profile directory. Only
        # print known option names, never caller-supplied values.
        conflicts = ["--" + name.replace("_", "-")
                     for name in ("session", "host_models", "assignments", "context", "agents_root")
                     if getattr(args, name) not in (None, [])]
        if conflicts:
            raise ValueError("--brief cannot use " + ", ".join(conflicts)
                             + ". Remove the listed options to keep --brief. No route was evaluated.")
    if not args.v3 and (args.mode is not None or args.user_preference is not None):
        raise ValueError("operating preferences require --v3")
    if not args.v3 and any((args.session, args.host_models, args.assignments)):
        raise ValueError("session, catalogue and assignments require --v3")
    if not getattr(args, "legacy", False):
        from .orchestration import build_adaptive_card
        facts = RouteFacts(args.objective.strip(), args.known_area, args.acceptance_criteria, args.files,
                           args.risk_assessment, getattr(args, "change_scope", "behavior"),
                           getattr(args, "read_only_task", False), getattr(args, "require_independent_review", False))
        if args.v3:
            from .workflow import owner_summary, plan
            if args.brief:
                summary = owner_summary(facts, config, mode=args.mode, user_preference=args.user_preference)
                data = {"summary": summary}
                if args.require_direct and summary["path"] != "direct":
                    return command_result("orchestrate", data=data, errors=({
                        "code": "DIRECT_UNAVAILABLE",
                        "message": "STOP. No edits. Keep the original scope and review requirements.",
                    },))
                if selector is not None and summary["path"] in ("direct", "investigate"):
                    from .focus import source_view
                    data["excerpts"] = source_view(selector, symbol=symbol)
                return command_result("orchestrate", data=data)
            session, models = _host_inputs(args)
            packets = _read_json(args.assignments) if args.assignments else []
            card = plan(facts, session, models, packets, config, mode=args.mode, user_preference=args.user_preference)
            if args.context or args.agents_root:
                from .discovery import rank
                from .assignments import role_intents
                ranked = rank(facts.objective, _orchestration_candidates(args), args.context)
                candidates = [a.name for a in ranked if a.name in role_intents() and a.model_binding == "per-task"]
            else:
                candidates = []
            return command_result("orchestrate", data={"route_card": card, "suggestions": candidates[:3]})
        evidence = inspect_role_evidence(config, agents)
        card = build_adaptive_card(facts, config, evidence, _orchestration_candidates(args), args.context)
        return command_result("orchestrate", data={"route_card": card})
    decision = recommend_route(RouteFacts(args.objective.strip(), args.known_area, args.acceptance_criteria, args.files, args.risk_assessment))
    evidence = inspect_role_evidence(config, agents)
    resolved = resolve_route(decision, config, evidence)
    card = build_route_card(decision, config, evidence, _orchestration_candidates(args), args.objective, args.context)
    card["execution"] = {
        "requested_lane": resolved.data.get("requested_lane"),
        "requested_role": resolved.data.get("requested_role"),
        "effective_lane": resolved.data.get("effective_lane"),
        "effective_role": resolved.data.get("effective_role"),
        "effective_model": resolved.data.get("effective_model"),
        "fallback": resolved.data.get("fallback"),
    }
    return command_result("orchestrate", data={"route_card": card}, diagnostics=resolved.diagnostics, errors=resolved.errors)


def handle_benchmark(args: argparse.Namespace) -> CommandResult:
    root = Path(__file__).resolve().parents[1]
    if not (root / "benchmarks").is_dir():
        raise DomainError("SOURCE_REQUIRED", "The offline benchmark corpus is in the GitHub source distribution")
    return run_benchmark(root, args.repeat)


def handle_activate(args: argparse.Namespace) -> CommandResult:
    _home, state, agents = _runtime_paths()
    return run_activation(args, state, agents)


def handle_profiles(args: argparse.Namespace) -> CommandResult:
    _home, state, agents = _runtime_paths()
    if args.phase == "preview":
        ensure_private_directory(state)
        ensure_agents_root(agents)
        config = load_config(state)
        _token, result = preview_profiles(args.action, config, agents, state)
        return result
    if _TOKEN_RE.fullmatch(args.token) is None:
        raise DomainError("PLAN_INVALID", "plan token has invalid syntax")
    return apply_profiles(args.action, args.token, agents, state, approval=args.approval)


def handle_voltagent(args: argparse.Namespace) -> CommandResult:
    _home, state, agents = _runtime_paths()
    if args.voltagent_action == "inventory":
        return pack_inventory()
    if args.voltagent_action == "status":
        return pack_status(agents)
    if args.phase == "preview":
        ensure_private_directory(state)
        ensure_agents_root(agents)
        _token, result = preview_voltagent_install(agents, state, action=args.voltagent_action)
        return result
    if _TOKEN_RE.fullmatch(args.token) is None:
        raise DomainError("PLAN_INVALID", "plan token has invalid syntax")
    return apply_voltagent_install(args.token, agents, state, approval=args.approval, action=args.voltagent_action)


def _manifest_version() -> str:
    path = Path(__file__).absolute().parents[1] / ".codex-plugin" / "plugin.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        version = payload["version"]
    except (OSError, UnicodeError, json.JSONDecodeError, KeyError, TypeError) as error:
        raise DomainError("MANIFEST_INVALID", "plugin manifest version could not be read") from error
    if not isinstance(version, str) or not version:
        raise DomainError("MANIFEST_INVALID", "plugin manifest version is invalid")
    return version


def handle_version(args: argparse.Namespace) -> CommandResult:
    return command_result(
        "version",
        data={
            "manifest_version": _manifest_version(),
            "package_version": __version__,
            "schema_version": 1,
            "version": __version__,
        },
    )


def _plan_error(error: BaseException) -> DomainError:
    message = str(error).casefold()
    if "already used" in message:
        return DomainError("PLAN_CONSUMED", "plan token was already used")
    if "expired" in message:
        return DomainError("PLAN_EXPIRED", "plan has expired")
    if "not found" in message:
        return DomainError("PLAN_NOT_FOUND", "plan was not found")
    return DomainError("PLAN_INVALID", "plan could not be validated")


def _read_json(path, limit=256 * 1024):
    from .config import parse_config_bytes
    from .security import read_regular_nofollow
    if not path:
        raise ValueError("missing required JSON file")
    return parse_config_bytes(read_regular_nofollow(Path(path), limit))


def _read_report_input(path, limit=256 * 1024):
    """Portable inspection only. Dispatch, ledger and mutation inputs stay fail-closed."""
    if hasattr(os, "O_NOFOLLOW"):
        return _read_json(path, limit)
    from .config import parse_config_bytes
    from .security import read_checked_child, read_directory_nofollow

    candidate = Path(path)
    if not candidate.is_absolute():
        if candidate.anchor:
            raise SecurityError("expected a local JSON path")
        candidate = Path.cwd() / candidate
    if any(":" in part or part.endswith((" ", ".")) for part in candidate.parts[1:]):
        raise SecurityError("ambiguous JSON path")
    with read_directory_nofollow(candidate.parent) as parent:
        return parse_config_bytes(read_checked_child(parent, candidate.name, limit))


def _read_card(path):
    # The bounded packet file and the resulting assignments both contain
    # the owned paths. ASCII-escaped Unicode can further expand a saved card.
    return _read_json(path, 2 * 1024 * 1024)


def _host_inputs(args):
    session = _read_json(args.session) if args.session else {}
    if not isinstance(session, dict):
        raise ValueError("expected a host session object")
    if not args.host_models:
        return session, {}
    raw = _read_json(args.host_models, 2 * 1024 * 1024)
    return session, normalise_catalogue(raw)


def _admission_result(command, data):
    errors = [] if data.get("allowed", True) else [{"code": "USAGE_LIMIT", "message": "Blocked by usage policy"}]
    return command_result(command, data=data, errors=errors)


def handle_policy(args: argparse.Namespace) -> CommandResult:
    from .adaptive import policy

    result = policy()
    _home, state, _agents = _runtime_paths()
    result["preset"] = load_config(state).preset
    if args.host_models:
        from .catalogue import capability_report
        from .operating import starting_points
        models = normalise_catalogue(_read_report_input(args.host_models, 2 * 1024 * 1024))
        mode = args.mode or "auto"
        result = dict(schema_version=3, preset=result["preset"], catalogue=describe(models),
                      capabilities=capability_report(models), operating_mode=mode,
                      adaptive_starting_points=starting_points(models, mode), runtime_observed=False)
    elif args.mode:
        raise ValueError("policy --mode requires --host-models")
    return command_result("policy", data=result)


def handle_select(args: argparse.Namespace) -> CommandResult:
    from .adaptive import spawn_settings, validate_selection
    _home, state, _agents = _runtime_paths()
    if args.card:
        from .dispatch import admit, checked_card
        card = checked_card(_read_card(args.card), args.task)
        try:
            if (args.decision or args.task_kind or args.user_override or args.preset or
                    not all((args.session, args.assignment, args.task, args.request))):
                raise ValueError("card selection requires session, assignment, task and request without v2 flags")
            config = load_config(state)
            session, models = _host_inputs(args)
            request = _read_json(args.request)
        except (ValueError, OSError):
            if args.assignment == "owner":
                from .ledger import revoke_owner_preflight
                revoke_owner_preflight(state, args.task)
            raise
        data = admit(state, args.task, card, args.assignment, request, session, models, config,
                     user_preference=args.user_preference)
        return _admission_result("select", data)
    config = load_config(state)
    if args.user_preference is not None or any((args.session, args.assignment, args.task, args.request)) or not args.task_kind:
        raise ValueError("use a task kind with --decision or use --card")
    decision = _read_json(args.decision, 64 * 1024)
    models = normalise_catalogue(_read_json(args.host_models, 2 * 1024 * 1024))
    if config.preset == "selected":
        raise ValueError("selected preset requires a v3 session")
    selection = validate_selection(decision, models, task_kind=args.task_kind,
                                   preset=args.preset or config.preset, user_override=args.user_override)
    from .catalogue import MODES
    if selection["reasoning_effort"] in MODES:
        raise ValueError("native orchestration modes cannot be used for worker dispatch")
    return command_result("select", data={
        "schema_version": 2,
        "selection": selection,
        "spawn_settings": spawn_settings(selection),
        "status": "validated_for_dispatch",
        "host_catalog_provenance": "caller_supplied; host must verify origin and freshness",
        "runtime_observed": False,
    })


def handle_usage(args: argparse.Namespace) -> CommandResult:
    from .usage import assess_usage, estimate_usage, forecast
    if args.brief and (args.operation != "status" or args.request is not None or args.card is not None):
        raise ValueError("--brief requires usage status --task ID without a request or card")
    if args.operation:
        if any(x is not None for x in (args.ledger, args.packet, args.max_calls, args.max_retries, args.max_tokens)):
            raise ValueError("use request limits for ledger operations")
        request = {} if args.operation == "status" and not args.request else _read_json(args.request, 2 * 1024 * 1024)
        if not isinstance(request, dict) or (args.card and args.operation != "outcome"):
            raise ValueError("invalid operation request or unexpected card")
        if args.operation in ("estimate", "forecast"):
            if args.task:
                raise ValueError("estimation does not open task state")
            if args.operation == "estimate" and set(request) == {"usage", "rates"}:
                return command_result("usage", data=estimate_usage(**request))
            if args.operation == "forecast" and set(request) in ({"group", "observations"}, {"group", "observations", "max_age_ms"}):
                return command_result("usage", data=forecast(**request))
            raise ValueError("missing or unexpected estimation fields")
        if not args.task:
            raise ValueError("ledger operations require --task")
        from .ledger import operate
        _home, state, _agents = _runtime_paths()
        if args.operation == "outcome":
            from .dispatch import outcome
            return command_result("usage", data=outcome(state, args.task, _read_card(args.card), request))
        result = operate(state, args.task, args.operation, request)
        if args.brief:
            from .ledger import status_summary
            return command_result("usage", data=status_summary(result))
        return _admission_result("usage", result)
    if args.task or args.request or args.card or not args.ledger or not args.packet:
        raise ValueError("usage requires --ledger and --packet or an operation")
    result = assess_usage(_read_json(args.ledger, 512 * 1024), args.packet,
                          8 if args.max_calls is None else args.max_calls,
                          2 if args.max_retries is None else args.max_retries, args.max_tokens)
    return _admission_result("usage", result)


def dispatch(args: argparse.Namespace) -> CommandResult:
    handlers = {
        "policy": handle_policy,
        "usage": handle_usage,
        "select": handle_select,
        "setup": handle_setup,
        "activate": handle_activate,
        "doctor": handle_doctor,
        "status": handle_status,
        "configure": handle_configure,
        "route": handle_route,
        "orchestrate": handle_orchestrate,
        "catalog": handle_catalog,
        "benchmark": handle_benchmark,
        "profiles": handle_profiles,
        "voltagent": handle_voltagent,
        "version": handle_version,
    }
    try:
        return handlers[args.command](args)
    except DomainError as error:
        return error_result(args.command, error.code, str(error))
    except PlanError as error:
        mapped = _plan_error(error)
        return error_result(args.command, mapped.code, str(mapped))
    except ProfileConflict as error:
        mapped = _plan_error(error)
        if mapped.code != "PLAN_INVALID" or "plan" in str(error).casefold():
            return error_result(args.command, mapped.code, str(mapped))
        return error_result(args.command, "PROFILE_CONFLICT", str(error))
    except PackError as error:
        mapped = _plan_error(error)
        if mapped.code != "PLAN_INVALID" or "plan" in str(error).casefold():
            return error_result(args.command, mapped.code, str(mapped))
        return error_result(args.command, "VOLT_PACK_CONFLICT", str(error))
    except ConfigError as error:
        return error_result(args.command, "CONFIG_INVALID", str(error))
    except SecurityError as error:
        return error_result(args.command, "SECURITY_REFUSED", str(error))
    except ValueError as error:
        return error_result(args.command, "INVALID_ARGUMENTS", str(error))
    except OSError:
        return error_result(args.command, "FILESYSTEM_ERROR", "filesystem operation failed safely")


def _json_requested(argv: Sequence[str]) -> bool:
    return "--json" in argv


def _command_for_error(argv: Sequence[str]) -> str:
    for value in argv:
        if value in COMMANDS:
            return value
    return "unknown"


def _render(result: CommandResult, as_json: bool) -> None:
    if not as_json and result.command == "setup":
        print(render_setup_result(result))
        return
    print(render_json(result) if as_json else render_human(result))


def _redacted_debug_traceback(args: argparse.Namespace) -> str:
    """Return the active traceback without mutation authorization values.

    Debug mode is for maintainers, but an approval digest is still tied to an
    in-memory, short-lived mutation plan.  Treat it like the plan token so a
    failing debug session cannot copy either value into a terminal transcript.
    """

    rendered = traceback.format_exc()
    for attribute in ("token", "approval"):
        value = getattr(args, attribute, None)
        if isinstance(value, str) and value:
            rendered = rendered.replace(value, "[REDACTED]")
    return rendered


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Execute one command and return its process exit status."""

    raw_arguments = tuple(sys.argv[1:] if argv is None else argv)
    as_json = _json_requested(raw_arguments)
    parser = build_parser()
    try:
        args = parser.parse_args(raw_arguments)
        as_json = bool(getattr(args, "json", False))
    except SystemExit as exit_request:
        # argparse can print help and exit before validating any other option.
        # No route was evaluated, so a guarded shell chain must not continue.
        if exit_request.code == 0 and any(
            arg.startswith("--require-d") and "--require-direct".startswith(arg.partition("=")[0])
            for arg in raw_arguments
        ):
            return 2
        raise
    except _ArgumentError:
        # argparse can include an entire unparsed suffix, even duplicated
        # approvals and data accidentally pasted into an unrelated command.
        command = _command_for_error(raw_arguments)
        help_command = "laneorchestrator" if command == "unknown" else "laneorchestrator " + command
        result = error_result(command, "INVALID_ARGUMENTS",
                              f"Check the command and arguments with {help_command} --help")
        _render(result, as_json)
        return 2

    try:
        result = dispatch(args)
    except Exception:
        result = error_result(args.command, "INTERNAL_ERROR", "unexpected internal error")
        _render(result, as_json)
        if os.environ.get("LANEORCHESTRATOR_DEBUG") == "1":
            sys.stderr.write(_redacted_debug_traceback(args))
        return 3
    _render(result, as_json)
    if result.errors and result.errors[0].get("code") == "INVALID_ARGUMENTS":
        return 2
    return 0 if result.ok else 1
