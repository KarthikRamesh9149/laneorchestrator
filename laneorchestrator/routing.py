"""Conservative, auditable routing for LaneOrchestrator tasks."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import re
import unicodedata
from typing import Dict, List, Optional, Sequence


MAX_OBJECTIVE_CHARS = 16 * 1024
HIGH_RISK_TERMS = {
    "authentication", "authorization", "auth", "credential", "credentials", "security", "oauth", "sso",
    "rbac", "permission", "permissions", "password", "secret", "secrets", "encryption", "encrypt", "pii", "gdpr",
    "payment", "payments", "refund", "refunds", "billing", "financial", "ledger", "invoice", "invoices",
    "migration", "schema", "database", "backfill", "retention", "purge", "delete", "deletion", "concurrency",
    "idempotency", "deployment", "deploy", "production", "certificate", "certificates", "iam", "rollback",
    "login", "session", "jwt", "oidc", "mfa", "acl", "cors", "tls", "kms", "backup", "restore", "infrastructure",
    "firewall", "tenant", "compliance", "hipaa", "medical", "tax", "settlement", "webhook", "audit", "xss", "csrf",
    "vulnerability", "vulnerabilities", "decrypt", "deployments", "rce", "ssrf", "chargebacks",
}
HIGH_RISK_PHRASES = {
    "access control", "access token", "account recovery", "api key", "bank transfer", "browser origin",
    "data integrity", "data retention", "endpoint response contract", "private key", "public api", "public contract",
    "public rest", "race condition", "response contract", "role based access", "session cookie", "signed webhook",
    "signature verification", "trusted issuer", "version outbound webhook", "webhook payload", "webhook request",
    "audit log", "disaster recovery", "multi factor", "sign in", "tenant isolation", "cross site scripting",
    "credit card", "data breach", "data erasure", "data export", "personal data", "privilege escalation",
    "remote code execution", "sql injection", "web hook", "wire transfer",
    "saml assertion", "signing key", "path traversal", "arbitrary file read", "arbitrary file reads",
}
RISK_TOKEN_ALIASES = {"2fa": "mfa", "authz": "authorization", "authorisation": "authorization", "oauth2": "oauth", "openid": "oidc"}
VALID_RISKS = ("low", "normal", "high", "unknown")
LOW_RISK_ACTIONS = frozenset({"adjust", "amend", "change", "correct", "fix", "rename", "replace", "update"})
LOW_RISK_TARGET_TOKENS = frozenset({
    "alt", "bullet", "caption", "comment", "date", "description", "error", "example", "flag", "grammar", "heading",
    "hint", "label", "link", "placeholder", "punctuation", "sentence", "spelling", "string", "text", "title", "token", "typo",
    "url", "variable", "wording",
})
LOW_RISK_OBJECTIVE_TOKENS = LOW_RISK_ACTIONS | LOW_RISK_TARGET_TOKENS | {
    "a", "accessibility", "an", "anchor", "api", "architecture", "approved", "breadcrumb", "broken", "button", "capitalization", "changelog",
    "checklist", "cli", "client", "code", "color", "command", "component", "contributor", "css", "development", "diagram", "docstring",
    "documented", "documentation", "enum", "error", "established", "existing", "faq", "field", "file", "fixture", "form",
    "glossary", "guide", "help", "in", "issue", "keyboard", "known", "local", "log", "map", "mark", "message", "misleading", "mistake",
    "misspelled", "mock", "model", "name", "note", "notes", "of", "one", "operations", "outdated", "ownership", "page", "panel",
    "payload", "policy", "preferences", "product", "readme", "release", "repository", "response", "sample", "screenshot", "section",
    "setup", "shortcut", "snapshot", "source", "spacing", "stale", "static", "story", "table", "team", "template", "terminology", "test",
    "the", "to", "troubleshooting", "tutorial", "unit",
}
LOW_RISK_CONTEXT_TOKENS = frozenset({
    "accessibility", "api", "architecture", "breadcrumb", "button", "changelog", "cli", "client", "code", "component", "contributor",
    "css", "development", "diagram", "documentation", "docstring", "error", "example", "faq", "form", "guide", "help", "keyboard",
    "local", "log", "mistake", "mock", "operations", "page", "panel", "readme", "release", "repository", "sample", "screenshot", "source", "story", "team", "typo",
    "template", "test", "troubleshooting", "tutorial", "unit",
})


@dataclass(frozen=True)
class RouteFacts:
    """Facts that are required to make a conservative lane recommendation."""

    objective: str
    known_area: bool
    acceptance_criteria: bool
    files: int
    risk: str
    change_scope: str = "behavior"
    read_only: bool = False
    require_review: bool = False


def normalize(value: str) -> str:
    """Normalize punctuation so hyphenation cannot evade risk phrases."""
    return " ".join(RISK_TOKEN_ALIASES.get(token, token) for token in re.findall(r"[a-z0-9]+", value.casefold()))


def contains_term(text: str, term: str) -> bool:
    return bool(re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", text))


def validate_route_facts(facts: RouteFacts) -> RouteFacts:
    """Validate a route request before deriving a recommendation."""
    if type(facts) is not RouteFacts:
        raise ValueError("route facts must be a RouteFacts instance")
    if type(facts.objective) is not str:
        raise ValueError("--objective must be a string")
    if type(facts.known_area) is not bool:
        raise ValueError("--known-area must be a boolean")
    if type(facts.acceptance_criteria) is not bool:
        raise ValueError("--acceptance-criteria must be a boolean")
    if type(facts.files) is not int:
        raise ValueError("--files must be an integer")
    if type(facts.risk) is not str:
        raise ValueError("--risk-assessment must be a string")
    if type(facts.change_scope) is not str or facts.change_scope not in ("behavior", "editorial"):
        raise ValueError("--change-scope must be behavior or editorial")
    if type(facts.read_only) is not bool or type(facts.require_review) is not bool:
        raise ValueError("read-only and independent-review facts must be booleans")
    if not facts.objective.strip():
        raise ValueError("--objective must not be blank")
    if len(facts.objective.strip()) > MAX_OBJECTIVE_CHARS:
        raise ValueError("--objective must not exceed {0} characters".format(MAX_OBJECTIVE_CHARS))
    if facts.files < 1:
        raise ValueError("--files must be at least 1")
    if facts.risk not in VALID_RISKS:
        raise ValueError("--risk-assessment must be one of: {0}".format(", ".join(VALID_RISKS)))
    return facts


def high_risk_signals(objective: str) -> List[str]:
    """Return normalized, sorted high-risk terms and phrases from an objective."""
    normalized = normalize(objective)
    return sorted(term for term in HIGH_RISK_TERMS | HIGH_RISK_PHRASES if contains_term(normalized, term))


def _visible_text(objective: str) -> str:
    """Preserve case until code identifier boundaries have been inspected."""
    return ''.join(char for char in unicodedata.normalize('NFKC', objective)
                   if unicodedata.category(char) != 'Cf')


def _adaptive_text(objective: str) -> str:
    """Normalize the same visible text for both risk and scope backstops."""
    # Detect compatibility-width text, invisible format characters and common
    # Latin/Cyrillic lookalikes without treating every non-English task as risky.
    # This is a lexical backstop, not a substitute for Astra's semantic review.
    visible = _visible_text(objective).casefold()
    visible = visible.translate(str.maketrans({
        'а': 'a', 'е': 'e', 'о': 'o', 'р': 'p', 'с': 'c', 'у': 'y',
        'х': 'x', 'і': 'i', 'ј': 'j', 'ѕ': 's', 'ԁ': 'd',
    }))
    return visible


def adaptive_risk_signals(objective: str) -> List[str]:
    """Unicode-aware lexical evidence for the adaptive (v2) contract."""
    return high_risk_signals(_adaptive_text(objective))


_RESTORE_NUMERIC_SIGN = re.compile(
    r"\bround(?:ed|ing)?[ \t]+(?:(?:an?|the|its)[ \t]+)?"
    r"(?:(?:absolute|numeric)[ \t]+)?(?:magnitudes?|numbers?|values?|decimals?)\b"
    r"[^.;!?\n]{0,100}?(?:\bthen|\band|,)[ \t]+restore[ \t]+"
    r"(?:(?:the|its)[ \t]+(?:original[ \t]+)?|(?=sign[ \t]+for[ \t]+))sign"
    r"(?:[ \t]+for[ \t]+(?:display|short and long labels))?"
    r"(?=[ \t]*(?:[.,;!?](?:\s|$)|$))"
)


_WORKFLOW_SIGNALS = frozenset({
    "access rules", "access rule", "privacy controls", "privacy settings", "account balance",
    "account balances", "personal information", "stream recovery", "checkpoint recovery",
    "failover", "data loss", "data corruption", "irreversible", "truncate", "drop table",
    "drop column", "drop index", "wipe", "erase records", "erase data", "remove records",
    "access tokens", "refresh token", "refresh tokens", "passkey", "passkeys", "role checks",
    "grant access", "allow all", "deny to allow", "cross account", "cross workspace",
    "another workspace", "other users data", "another user s data", "multi tenant",
    "single sign on", "signing keys", "api keys", "private keys", "passwords", "sessions",
    "payout", "payouts", "chargeback", "double charge", "duplicate charges", "charge twice",
    "bank account", "card details", "transfer funds", "exactly once", "idempotent",
    "race conditions", "backfills", "migrations", "rollbacks", "webhooks",
})
_IDENTIFIER_BOUNDARY = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")

# A session that constrains model choice is a host setting. Checking a prior
# routing decision after authority is lost does not change any permissions.
# Keep both exceptions narrow and preserve all other signals in the request.
_HOST_SESSION = re.compile(
    r"\b(?:under|within|in|using) (?:(?:a|the|my|this) )?(?:(?:active|current|codex|host) )?"
    r"session with (?:(?:an?|the) )?(?:(?:explicit|existing|fixed) )?"
    r"(?:reasoning effort|thinking level|model|effort) (?:lock|denial|restriction|constraint)$"
)
_ACCESS_CONTEXT = re.compile(
    r"\b(?:access|accounts?|admins?|cookie|guests?|identit(?:y|ies)|privileges?|roles?|tokens?|users?)\b"
)
_RECHECK_CARD = re.compile(
    r"(?:please )?(?:reopen|recheck|revalidate|reassess|inspect|verify|replay) "
    r"(?:(?:a|the|my|this) )?(?:(?:previous|existing|saved|stale) )?"
    r"(?:task|routing|route|worker|dispatch) (?:card|decision|reservation) "
    r"(?:after|when|once) (?:the )?(?:user|host|owner|operator) (?:has )?"
    r"(?:revoked|withdrew|denied|removed) (?:write|edit|dispatch) permission"
)


_INVARIANT_CLAUSE = re.compile(r"(?:[.,] +preserv(?:e|ing)| +without (?:changing|modifying)) ")
_VIEW_ONLY = re.compile(
    r"(?:please )?(?:fix|correct|improve|adjust|compute|format|calculate) "
    r"(?:(?:the|a|an) )?(?:(?:existing|current|visible|daily|weekly|monthly|overall) )?"
    r"(?:chart|layout|grouping|summary|display|rounding|total|sum|average|count|duration|"
    r"format|sort|calculation)(?: (?:layout|order|format|calculation|duration|display|rounding))?"
)
_UNCHANGED = {"audit history", "state", "comments", "errors", "values", "formatting",
              "labels", "order", "metadata", "output", "behavior", "behaviour"}


def _history_is_invariant(visible: str) -> bool:
    """Only a bounded view or calculation with a closed list of unchanged properties."""
    if len(visible) > 256:
        return False
    parts = _INVARIANT_CLAUSE.split(visible)
    if len(parts) != 2 or not _VIEW_ONLY.fullmatch(parts[0]):
        return False
    items = re.split(r", (?:and )?| and ", parts[1].removesuffix("."))
    items = [item.removeprefix("the ").removeprefix("existing ") for item in items]
    return items.count("audit history") == 1 and len(items) <= 6 and set(items) <= _UNCHANGED


def workflow_risk_signals(objective: str, *, bounded: bool = False) -> List[str]:
    """Inspect prose and common code identifiers, preserving v1 and v2 policy."""
    visible = _adaptive_text(objective)
    split = _adaptive_text(_IDENTIFIER_BOUNDARY.sub(" ", _visible_text(objective)))
    signals = set(high_risk_signals(visible))
    if split != visible:
        signals.update(high_risk_signals(split))
    normalized = normalize(visible)
    identifiers = normalize(split)
    for text in {normalized, identifiers}:
        signals.update(term for term in _WORKFLOW_SIGNALS if contains_term(text, term))
    if visible.isascii():
        if bounded and signals == {"audit"} and objective.isascii() and _history_is_invariant(visible):
            signals.remove("audit")
        if ("session" in signals and normalized.split().count("session") == 1
                and identifiers.split().count("session") == 1 and _HOST_SESSION.search(normalized)
                and not _ACCESS_CONTEXT.search(identifiers)):
            signals.remove("session")
        if "permission" in signals and _RECHECK_CARD.fullmatch(normalized):
            signals.remove("permission")
    # A second restore, a file extension or a different clause is ambiguous.
    # Never remove a signal by globally replacing text in the objective.
    if ("restore" in signals and normalized.split().count("restore") == 1
            and identifiers.split().count("restore") == 1
            and _RESTORE_NUMERIC_SIGN.search(visible)):
        signals.remove("restore")
    return sorted(signals)


def workflow_editorial_target(objective: str) -> bool:
    """Limit risk-topic discounts to a single inspected wording task.

    A heading plus a second change, or instructions in a script we cannot
    recognise, are insufficient evidence to lower the review requirement.
    """
    visible = _adaptive_text(objective)
    if not visible.isascii() or any(c in visible for c in ";&+|/\n"):
        return False
    words = normalize(visible).split()
    actions = {"fix", "correct", "rename", "update", "add"}
    targets = {"typo", "spelling", "heading", "caption", "sentence", "wording", "comment",
               "description", "reference", "glossary", "punctuation"}
    if ("and" in words or sum(w in actions for w in words) != 1
            or not set(words) & targets):
        return False
    if has_editorial_target(visible):
        return True
    # Additional named topics require both an exact text target and a document.
    # Never erase a sensitive word and reassess a different clause.
    topics = {"payment", "payments", "login", "deployment", "auth", "billing", "refund", "refunds"}
    documents = {"documentation", "guide", "readme", "glossary", "docs"}
    return (bool(set(words) & documents)
            and set(words) <= topics | targets | documents | {
                "correct", "fix", "rename", "update", "a", "an", "one", "the", "in", "of", "for",
                "about", "please", "misspelled", "misleading", "stale", "md",
            })


_REQUEST = (r"(?:^|[.!?,;:\n\u2013\u2014]|\b(?:but|and)\b)\s*(?:[-*•] )?"
            r"(?:(?:can|could|would) you )?(?:please )?")
_END = r"(?=\s*(?:$|[.!?,;:\n\u2013\u2014]))"
_LIMIT = r"(?= (?:for now|yet|until|and|then|before|unless|without|pending)\b)"
_QUALIFIED = "(?:" + _END + "|" + _LIMIT + ")"
_PLAN = r"(?:(?:a|an|the) )?(?:(?:short|brief|detailed|step[ -]by[ -]step|implementation|migration|execution) ){0,3}plan"
_ASK = r"(?:(?:i|we) (?:want|need)|give(?: me| us)?|show (?:me|us)|provide|create|make|draft|outline|return|share|write)"
_GLOBAL_TARGET = r"(?:anything|(?:(?:any|the) )?(?:files?|code|repo|repository))"
_INVOCATION = re.compile(
    r"^\s*(?:(?:please )?use )?\$laneorchestrator(?::laneorchestrator)?(?:\s+--v3)?(?:\s+to)?[\s,:]+")

# A feasibility question can mention workers, writable paths and a budget
# without asking to start anything. Match the request itself, not terms in
# UI copy or an instruction such as "implement a budget check".
_CAPACITY_REQUEST = re.compile(
    r"^(?:please )?(?:(?:(?:can|could|would) you (?:please )?)?"
    r"(?:check|assess|determine|explain|confirm|verify|tell (?:me|us)|find out) "
    r"(?:if|whether|how many|how much) "
    r"|(?:can|could|would|should|will) (?!you\b)"
    r"|(?:do|does|did) (?!you\b)|(?:is|are|am) "
    r"|how (?:many|much) |what(?:['’]s| is| are) )")
_CAPACITY_TERM = re.compile(
    r"\b(?:in parallel|parallel run|parallelis[em]|parallelize|simultaneously|at (?:the )?same time|"
    r"(?:run|work) together|concurrently|overlap|concurrency|slots?|capacity|budgets?|launches|"
    r"credits|allowance|afford|(?:enough|many|remaining|available) (?:calls|tokens)|"
    r"(?:calls|tokens) (?:left|available|remain(?:ing)?))\b")
_QUESTION_BOUNDARY = re.compile(
    r"[?!;]|\.(?=\s|$)|[,\n:]\s*(?=(?:please |can |could |would |should |will |"
    r"do |does |did |is |are |am |how |what\b|check |assess |confirm |verify ))")


def capacity_question(objective: str) -> bool:
    """Recognise a requested assessment, without granting any permission."""
    for clause in _QUESTION_BOUNDARY.split(_adaptive_text(objective)):
        request = _INVOCATION.sub("", " ".join(clause.split()))
        if _CAPACITY_REQUEST.match(request) and _CAPACITY_TERM.search(request):
            return True
    return False


_PRIORITY_REQUEST = _REQUEST + r"(?:(?:first|then) (?:please )?)?"
_PLAN_REQUEST = re.compile(_PRIORITY_REQUEST + r"(?P<verb>plan)(?=\s|$|[.!?,;:](?:\s|$))")
_PLAN_CALL = re.compile(r"\bplan\(")
_PLAN_CONTRACT = re.compile(
    r"plan (?:accepts|yields|produces|returns) "
    r"(?:(?:a|an|the) \w+|(?:none|null|undefined|true|false)\b|\[\]|\{\})")
_WORKERS = (r"(?:(?:any|new|more|other|additional|a|an|the|another|extra|separate|outside|"
            r"parallel|independent|specialist|read[ -]only) ){0,4}"
            r"(?:workers?|(?:sub[ -]?)?agents?|specialists?)")
_PROHIBIT = r"(?:(?:you )?(?:must not|mustn['’]t|should not|shouldn['’]t|do not|don['’]t)|never)"
_NO_LAUNCH = re.compile(
    _PRIORITY_REQUEST + r"(?:" + _PROHIBIT + r" (?:delegate|(?:dispatch|launch|start|spawn|use|reserve|"
    r"assign|call|involve|invoke|run) " + _WORKERS + r")|no (?:delegation|delegating|" + _WORKERS + r")"
    r"|do (?:it|this) yourself|work (?:alone|solo))\b"
    r"|\bwithout (?:delegating|delegation|(?:dispatching|launching|starting|spawning|reserving|using|assigning|calling|"
    r"involving|invoking|running) " + _WORKERS + r")\b")
_EDIT_REQUEST = re.compile(
    _REQUEST + r"(?:add|adjust|apply|build|change|correct|create|delete|edit|fix|implement|modify|move|"
    r"patch|refactor|remove|rename|replace|repair|update|write)\b")


# Anchor requests for a plan to their own clause. An edit to the plan, a
# read-only field or a quoted label is not a request to defer implementation.
_PLAN_OBJECT = re.compile(
    _PRIORITY_REQUEST + _ASK + r" " + _PLAN + r"(?!\.\w)"
    r"(?:" + _END + r"|(?= (?:[+&/]|(?:for|of|on|to|about|first|before|with|without|"
    r"including|and|then|but|that|which|covering|describing|outlining|showing|detailing)\b)))"
)
# A conjunction by itself is not permission to write. Only recognise an
# immediate, affirmative follow-through. Separate holds still apply.
_FOLLOW_THROUGH = re.compile(
    r",? (?:and then|and|then) (?:please )?"
    r"(?:implement|apply|fix|patch|refactor|repair|execute|carry out)\b"
)
_PLAN_ONLY = re.compile(
    _PRIORITY_REQUEST + r"(?:"
    r"(?:just|only) plan\b"
    r"|(?:"
    r"(?:just|only) (?:" + _ASK + r" )?" + _PLAN +
    r"|(?:i|we) (?:only|just) (?:want|need) " + _PLAN +
    r"|" + _ASK + r" (?:just|only) " + _PLAN +
    r"|(?:" + _ASK + r" )?" + _PLAN + r"[ -]only"
    r"|stop (?:at|after) the plan|planning only)"
    r"(?:" + _QUALIFIED + r"|(?= (?:for|to|of|on|about)\b)))"
)


# An explicit hold applies to the entire request. Anchor the instruction so
# a label or the name of an approval feature does not by itself stop work.
_APPROVAL = (r"(?:(?:my|our|the|explicit|prior|user|your|final|owner|team|manager|client|written|manual) ){0,3}"
             r"(?:approval|permission|confirmation|consent|sign[ -]?off|go[ -]?ahead|green light|ok(?:ay)?)")
_CONFIRM = (r"(?:(?:i|we|(?:the )?(?:user|owner|team|client|manager)) "
            r"(?:approves?|confirms?|agrees?|says? yes|reviews? (?:it|the plan)|signs? off|"
            r"gives? (?:you )?" + _APPROVAL + r"|(?:(?:have|has) )?(?:approved|confirmed|agreed|signed off)))")
# Trailing conditions can be separated from the verb by an entire object.
# A bare noun needs a boundary so UI text like "approval status" stays local.
_CONSENT = (r"(?:(?:receiving|obtaining|getting|securing|awaiting|"
            r"(?:you|we) (?:get|receive|obtain|have|secure)) )?"
            + _APPROVAL + r"(?:" + _QUALIFIED + r"|(?= (?:is|has|comes|from|of|on|to|by|for|in)\b))")
_CONDITION = (r"(?<![\w'\"‘“`])(?<!only )(?:only )?(?:after|once|when|if|upon|pending|subject to|with) "
              r"(?:" + _CONFIRM + r"|approved|signed off|" + _CONSENT + r")\b")
_WAIT = re.compile(
    _PRIORITY_REQUEST + r"(?:"
    r"(?:wait|pause|hold|ask|stop)(?: and ask)? (?:for |until )"
    r"(?:" + _APPROVAL + "|" + _CONFIRM + r"|approved|(?:me|us)(?: to (?:approve|confirm|sign off))?)"
    r"|(?:get|obtain|seek|request|require) " + _APPROVAL +
    r"|(?:ask|(?:check|confirm) with) (?:me|us) (?:first|before|for approval|to (?:approve|confirm|sign off))"
    r"|(?:pending|await) " + _APPROVAL +
    r"|hold off (?:on )?(?:edits?|editing|changes|implementation|writing|until)"
    r"|" + _PROHIBIT + r" (?:proceed|start|make changes|begin|act|continue|implement|edit|write) "
    r"(?:before|until|without)"
    r"|(?:only )?(?:edit|write|implement|start|proceed|make changes) (?:only )?(?:after|with|once) "
    r"(?:" + _APPROVAL + "|" + _CONFIRM + r"|approved)"
    r")\b|" + _CONDITION)


def _request_text(objective: str) -> str:
    # An opening restriction can follow whitespace or a pasted skill invocation.
    return _INVOCATION.sub("", re.sub(r"[^\S\n]+", " ", _adaptive_text(objective)).strip())


def _plan_only(visible: str) -> bool:
    if _PLAN_ONLY.search(visible) or _WAIT.search(visible):
        return True
    if any(not _FOLLOW_THROUGH.match(visible, request.end()) for request in _PLAN_OBJECT.finditer(visible)):
        return True
    # A function description can start a sentence. Only disambiguate
    # after both an edit request and a reference to the callable. Keep
    # checking the rest of the request for an actual instruction to plan.
    edit = _EDIT_REQUEST.search(visible)
    call = _PLAN_CALL.search(visible)
    for match in _PLAN_REQUEST.finditer(visible):
        start = match.start("verb")
        if (edit and call and max(edit.end(), call.end()) <= start
                and visible[match.start():start].strip() in (".", "")
                and _PLAN_CONTRACT.match(visible, start)):
            continue
        return True
    return False


def worker_prohibited(objective: str) -> bool:
    """Veto delegation independently of permission to edit."""
    visible = _request_text(objective)
    return bool(_plan_only(visible) or _NO_LAUNCH.search(visible))


def workflow_scope_uncertain(objective: str) -> bool:
    """Obvious missing targets and explicit read-only constraints trump write hints."""
    visible = _request_text(objective)
    words = normalize(visible).removeprefix("please ")
    if words in {"fix it", "fix this", "fix everything", "make it better", "do it", "do the thing",
                 "improve things", "handle it", "fix stuff", "make it work", "do whatever is needed",
                 "review only"}:
        return True
    # A standalone trailing qualifier applies to the task. A narrower
    # clause like "without editing the schema" may allow other files.
    if _plan_only(visible) or (_NO_LAUNCH.search(visible) and not _EDIT_REQUEST.search(visible)):
        return True
    # A time limit or following instruction does not lift a no-edit order.
    # Keep place-specific exclusions ("files in services/") local.
    if re.search(r"(?:\bwithout (?:editing|(?:editing|changing|modifying) " + _GLOBAL_TARGET +
                 r"|making (?:the change|(?:any )?(?:(?:code|file) )?(?:changes|edits|modifications)))"
                 r"|\(read[ -]only\))" + _QUALIFIED, visible):
        return True
    # Require clause boundaries for an instruction. A label, a file attribute
    # or a scoped exclusion such as "without editing the toolbar" can be local.
    return bool(re.search(
        _PRIORITY_REQUEST + r"(?:"
        r"(?:just|only) (?:inspect|investigate|review)\b|"
        r"(?:no implementation|keep (?:this|it|the task) read[ -]only)"
        r"(?:" + _QUALIFIED + r"|(?= (?:for|to|of|on|about)\b))|"
        r"(?:no |" + _PROHIBIT + r" make (?:any )?)(?:(?:code|file) )?"
        r"(?:changes|modifications|edits)(?: to " + _GLOBAL_TARGET + r")?" + _QUALIFIED +
        r"|no (?:edits|writes|file changes)|without editing|" +
        _PROHIBIT + r" (?:edit|implement|write (?:to disk|(?:to )?" + _GLOBAL_TARGET + r")|"
        r"write" + _QUALIFIED + r"|"
        r"execute (?:it|the plan)|"
        r"(?:change|modify|touch) (?:anything|(?:(?:the|any) )?(?:files|code|repo|repository)))|"
        r"read[ -]only investigation|(?:read[ -]only|review only|inspect only)" + _QUALIFIED +
        r"|investigate only|plan only)\b", visible))


def has_editorial_target(objective: str) -> bool:
    """Require visible editorial scope before discounting a risk-topic word.

    This backstop is intentionally conservative and is not proof of inspected
    scope. Astra still checks the actual diff and mixed behavioral changes.
    """
    normalized = _adaptive_text(objective)
    if set(adaptive_risk_signals(normalized)) & {'password', 'secret', 'secrets', 'credential', 'credentials', 'access token', 'api key', 'private key', 'signing key'}:
        return False
    targets = {'typo', 'spelling', 'heading', 'sentence', 'comment', 'caption',
               'glossary', 'wording', 'documentation', 'readme', 'description', 'reference'}
    words = set(normalize(normalized).split())
    # Positive vocabulary for a narrow wording-only objective, not an expanding
    # behavioral verb denylist. Unknown phrasing retains review when risk words
    # are present. This gate never affects ordinary low-risk tasks without them.
    editorial_words = targets | {
        'fix', 'correct', 'rename', 'update', 'add', 'please', 'one', 'a', 'an',
        'the', 'in', 'of', 'for', 'from', 'to', 'about', 'describing', 'with',
        'and', 'spelling', 'punctuation', 'misspelled', 'misleading', 'stale',
        'security', 'guide', 'authentication', 'authorization', 'oauth',
        'password', 'privacy', 'policy', 'invoice', 'help', 'page', 'schema',
        'file', 'index', 'clinician', 'command', 'example', 'contributor',
        'architecture', 'overview', 'unit', 'test', 'benchmark', 'event',
        'name', 'adapter', 'database', 'data', 'store', 'sol', 'terra', 'low',
        'high', 'using',
    }
    return bool(words & targets) and words.issubset(editorial_words)


def is_bounded_low_risk_objective(objective: str) -> bool:
    """Allow Luna only for an ASCII-only, bounded editorial objective."""
    if not objective.isascii():
        return False
    tokens = normalize(objective).split()
    token_set = set(tokens)
    return (
        len(tokens) >= 3
        and tokens[0] in LOW_RISK_ACTIONS
        and bool(token_set & LOW_RISK_TARGET_TOKENS)
        and bool(token_set & LOW_RISK_CONTEXT_TOKENS)
        and ("token" not in token_set or {"css", "color"}.issubset(token_set))
        and token_set.issubset(LOW_RISK_OBJECTIVE_TOKENS)
    )


def route_payload(
    facts: RouteFacts,
    lane: str,
    model: str,
    signals: Sequence[str],
    non_ascii_objective: bool = False,
) -> Dict[str, object]:
    """Build the stable v1 JSON payload used by direct and legacy callers."""
    if signals:
        reason = "high-risk signal"
    elif non_ascii_objective:
        reason = "non-ASCII objective requires review"
    elif facts.risk == "high":
        reason = "explicit high-risk assessment"
    elif facts.risk == "unknown":
        reason = "risk assessment required"
    elif lane == "sol-plan-terra-sol-review":
        reason = "low-risk objective not recognized"
    elif lane == "luna":
        reason = "bounded known-area task"
    elif facts.risk == "low":
        reason = "low-risk requirements not met"
    else:
        reason = "default implementation lane"
    return {
        "schema_version": 1,
        "lane": lane,
        "model": model,
        "reasoning_effort": "high",
        "reason": reason,
        "signals": list(signals),
        "assessment": {
            "risk": facts.risk,
            "known_area": facts.known_area,
            "acceptance_criteria": facts.acceptance_criteria,
            "files": facts.files,
        },
    }


def recommend_route(facts: RouteFacts) -> Dict[str, object]:
    """Return the stable v1 route recommendation for validated task facts."""
    facts = validate_route_facts(facts)
    signals = high_risk_signals(facts.objective)
    non_ascii_objective = not facts.objective.isascii()
    bounded_low_risk_objective = is_bounded_low_risk_objective(facts.objective)
    if signals or non_ascii_objective or facts.risk in {"high", "unknown"}:
        lane, model = "sol-plan-terra-sol-review", "gpt-5.6-sol"
    elif facts.risk == "low":
        if bounded_low_risk_objective and facts.known_area and facts.acceptance_criteria and facts.files == 1:
            lane, model = "luna", "gpt-5.6-luna"
        elif not bounded_low_risk_objective:
            lane, model = "sol-plan-terra-sol-review", "gpt-5.6-sol"
        else:
            lane, model = "terra", "gpt-5.6-terra"
    else:
        lane, model = "terra", "gpt-5.6-terra"
    return route_payload(facts, lane, model, signals, non_ascii_objective)


def positive_file_count(value: str) -> int:
    """Parse a strictly positive file count for the legacy argument parser."""
    try:
        count = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be an integer") from error
    if count < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return count


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run the legacy route command with its established output contract."""
    parser = argparse.ArgumentParser(description="Produce a conservative GPT-5.6 lane recommendation from explicit task facts.")
    parser.add_argument("--objective", required=True)
    parser.add_argument("--known-area", action="store_true")
    parser.add_argument("--acceptance-criteria", action="store_true")
    parser.add_argument("--files", type=positive_file_count, default=2)
    parser.add_argument("--risk-assessment", choices=VALID_RISKS, default="unknown")
    args = parser.parse_args(argv)
    facts = RouteFacts(
        objective=args.objective.strip(),
        known_area=args.known_area,
        acceptance_criteria=args.acceptance_criteria,
        files=args.files,
        risk=args.risk_assessment,
    )
    try:
        route = recommend_route(facts)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(route, indent=2))
    return 0
