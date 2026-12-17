"""Optional, read-only Codex model discovery and per-session event translation.

The caller owns the transport, launch decisions, event ordering and ledger.
Never treat advertised settings or a thread acknowledgement as runtime proof.
"""

from copy import deepcopy
import hashlib
import json
import re
import secrets

from .models import is_valid_model_id


_IDENTIFIER = re.compile(r"[A-Za-z0-9_.-]{1,128}")
_OPTION = re.compile(r"[a-z][a-z0-9_-]{0,63}")
_MAX_ROWS = 128


def _identifier(value):
    if not isinstance(value, str) or value in (".", "..") or not _IDENTIFIER.fullmatch(value):
        raise ValueError("expected a bounded host identifier")
    return value


def _thread_namespace(task):
    if len(_identifier(task)) > 80:
        raise ValueError("expected a bounded task identifier")
    return hashlib.sha256(b"laneorchestrator.task.v1\0" + task.encode("ascii")).hexdigest()


def _thread_digest(namespace, thread_id):
    value = namespace + "\0" + _identifier(thread_id)
    return hashlib.sha256(b"laneorchestrator.thread.v1\0" + value.encode("ascii")).hexdigest()


def thread_digest(task, thread_id):
    """Fingerprint a trusted thread for comparisons within one ledger task."""
    return _thread_digest(_thread_namespace(task), thread_id)


def _object(value):
    if not isinstance(value, dict):
        raise ValueError("expected a host object")
    return value


def _result(payload):
    if "error" in _object(payload):
        raise ValueError("host request failed")
    result = _object(payload.get("result", payload))
    if "error" in result or ("result" in payload and ("data" in payload or "models" in payload)):
        raise ValueError("invalid host response")
    return result


def _provider(provider, row):
    if "modelProvider" in row:
        advertised = _identifier(row["modelProvider"])
        if provider is not None and provider != advertised:
            raise ValueError("model provider changed")
        return advertised
    return provider


def _options(values):
    if (not isinstance(values, (tuple, list)) or len(values) > 32
            or any(not isinstance(item, str) or not _OPTION.fullmatch(item) for item in values)
            or len(set(values)) != len(values)):
        raise ValueError("invalid or duplicate model options")
    return list(values)


def catalogue_snapshot(payload, *, required_inputs=("text",)):
    """Reduce a complete snapshot to its format, provider and launch metadata."""
    result = _result(payload)
    cli = "models" in result
    if cli == ("data" in result) or result.get("nextCursor") is not None:
        raise ValueError("expected one complete model catalogue")
    rows = result["models" if cli else "data"]
    if not isinstance(rows, list) or len(rows) > _MAX_ROWS:
        raise ValueError("invalid model list")
    required = set(_options(required_inputs))
    provider = _provider(_provider(None, payload), result)
    catalogue = {}
    seen = set()
    for row in rows:
        provider = _provider(provider, _object(row))
        if cli:
            if row.get("visibility") != "list":
                continue
            model = row.get("slug")
            inputs = row.get("input_modalities", ["text"])
            input_source = "advertised" if "input_modalities" in row else "cli_text_default"
            default = row.get("default_reasoning_level")
            options = row.get("supported_reasoning_levels")
            field = "effort"
        else:
            if type(row.get("hidden")) is not bool:
                raise ValueError("model visibility is unknown")
            if row["hidden"]:
                continue
            model = row.get("model")
            inputs = row.get("inputModalities", ["text", "image"])
            input_source = "advertised" if "inputModalities" in row else "legacy_model_list_default"
            default = row.get("defaultReasoningEffort")
            options = row.get("supportedReasoningEfforts")
            field = "reasoningEffort"
        if not is_valid_model_id(model) or model in seen:
            raise ValueError("invalid or duplicate launch model")
        seen.add(model)
        inputs = _options(inputs)
        if not isinstance(options, list) or len(options) > 32:
            raise ValueError("invalid model effort options")
        efforts = _options([_object(entry).get(field) for entry in options])
        if not efforts or not required.issubset(inputs):
            continue
        if default is not None and default not in efforts:
            raise ValueError("default effort is not advertised")
        catalogue[model] = dict(efforts=efforts, default=default, inputs=inputs, input_source=input_source)
    source = "codex_debug_models" if cli else "app_server_model_list"
    return source, provider, catalogue


def catalogue_metadata(payload, *, required_inputs=("text",)):
    """Extract launch settings from a complete CLI or App Server catalogue."""
    rows = catalogue_snapshot(payload, required_inputs=required_inputs)[2]
    return {model: {key: row[key] for key in ("efforts", "default", "inputs")}
            for model, row in rows.items()}


def parse_catalogue(payload, *, required_inputs=("text",)):
    """Keep explicit option names, including unrecognised ones, for policy checks."""
    metadata = catalogue_metadata(payload, required_inputs=required_inputs)
    return {model: row["efforts"] for model, row in metadata.items()}


def discover_catalogue(request, *, provider=None):
    """Fetch all model/list pages via request(method, params), or fail closed."""
    params = {"includeHidden": False, "limit": 50}
    if provider is not None:
        params["modelProvider"] = _identifier(provider)
    rows = []
    seen = set()
    for _ in range(_MAX_ROWS):
        try:
            response = request("model/list", dict(params))
        except (OSError, ValueError, RuntimeError):
            raise ValueError("model/list request failed") from None
        page = _result(response)
        provider = _provider(_provider(provider, response), page)
        data = page.get("data")
        if ("models" in page or not isinstance(data, list) or len(rows) + len(data) > _MAX_ROWS
                or "nextCursor" not in page):
            raise ValueError("invalid model/list page")
        for row in data:
            provider = _provider(provider, _object(row))
        if provider is not None:
            params["modelProvider"] = provider
        rows.extend(data)
        cursor = page["nextCursor"]
        if cursor is None:
            result = {"data": rows, "nextCursor": None}
            if provider is not None:
                result["modelProvider"] = provider
            catalogue_metadata(result)
            return result
        if not isinstance(cursor, str) or not 1 <= len(cursor) <= 4096 or cursor in seen:
            raise ValueError("invalid or repeated model/list cursor")
        seen.add(cursor)
        params["cursor"] = cursor
    raise ValueError("model/list pagination limit exceeded")


_COUNTERS = {
    "input_tokens": "inputTokens", "cached_input_tokens": "cachedInputTokens",
    "output_tokens": "outputTokens", "reasoning_tokens": "reasoningOutputTokens",
}
_STATUSES = {"completed": "completed", "failed": "failed", "interrupted": "cancelled"}


def _validate_counters(values):
    if (any(type(n) is not int or not 0 <= n <= 10**12 for n in values.values())
            or values["cached_input_tokens"] > values["input_tokens"]
            or values["reasoning_tokens"] > values["output_tokens"]):
        raise ValueError("invalid or regressing thread counters")


def _counters(total):
    _object(total)
    values = {name: total.get(key) for name, key in _COUNTERS.items()}
    _validate_counters(values)
    if "totalTokens" in total and (type(total["totalTokens"]) is not int
                                   or total["totalTokens"] != values["input_tokens"] + values["output_tokens"]):
        raise ValueError("inconsistent token total")
    return values


def _settings(pair, *, partial=False):
    model, effort = _object(pair).get("model"), pair.get("effort")
    if set(pair) - {"model", "effort"} or not is_valid_model_id(model):
        raise ValueError("invalid model settings")
    if not partial or effort is not None:
        _options([effort])
    return dict(model=model, effort=effort)


def accepted_settings(reply, thread_id, *, provider=None):
    """Read the thread defaults from a correlated thread/start or resume reply."""
    result = _result(reply)
    if _object(result.get("thread")).get("id") != _identifier(thread_id):
        raise ValueError("thread acknowledgement belongs to another thread")
    if provider is not None and result.get("modelProvider") != _identifier(provider):
        raise ValueError("thread acknowledgement belongs to another provider")
    return _settings({"model": result.get("model"), "effort": result.get("reasoningEffort")}, partial=True)


def _mismatch(requested, evidence):
    return evidence is not None and any(
        value is not None and value != requested[key] for key, value in evidence.items()
    )


class HostSession:
    """Serial event consumer for one trusted connection and one task."""

    def __init__(self, session_id, *, task=None):
        self._session_id = _identifier(session_id)
        self._scope = "session" if task is None else "task"
        self._namespace = secrets.token_hex(32) if task is None else _thread_namespace(task)
        self._launches = {}
        self._owners = {}
        self._last_launch = {}
        self._totals = {}
        self._awaiting_totals = set()

    def _receipt(self, launch_id, thread_id, turn_id, requested, fresh, baseline, aggregate):
        receipt = dict(scope=self._scope, namespace=self._namespace, fresh=fresh,
                       digest=_thread_digest(self._namespace, thread_id))
        if self._scope == "task":
            binding = [receipt, launch_id, turn_id, requested, baseline, aggregate]
            encoded = json.dumps(binding, sort_keys=True, separators=(",", ":")).encode("ascii")
            receipt["turn_digest"] = hashlib.sha256(b"laneorchestrator.turn.v1\0" + encoded).hexdigest()
        return receipt

    def bind(self, launch_id, thread_id, turn_id, requested, *, accepted=None,
             fresh=False, baseline=None, aggregate=False):
        """Bind an acknowledged turn. Only a confirmed fresh thread starts at zero."""
        for key in (launch_id, thread_id, turn_id):
            _identifier(key)
        owner = (thread_id, turn_id)
        previous = self._last_launch.get(thread_id)
        if len(launch_id) > 80 or launch_id in self._launches or owner in self._owners or len(self._launches) >= 1000:
            raise ValueError("duplicate launch or turn, or session limit exceeded")
        if previous and self._launches[previous]["status"] == "running":
            raise ValueError("thread already has an active launch")
        if type(fresh) is not bool or type(aggregate) is not bool or (fresh and (previous or baseline is not None)):
            raise ValueError("invalid thread scope")
        requested = _settings(requested)
        accepted = _settings(accepted, partial=True) if accepted is not None else None
        if fresh:
            self._totals[thread_id] = dict.fromkeys(_COUNTERS, 0)
        elif baseline is not None:
            self._totals[thread_id] = _counters(baseline)
        self._owners[owner] = self._last_launch[thread_id] = launch_id
        self._launches[launch_id] = dict(
            launch_id=launch_id, status="running", requested=requested, accepted=accepted,
            observed=None, mismatch=_mismatch(requested, accepted), usage=None, aggregate=aggregate,
            host_thread=self._receipt(launch_id, thread_id, turn_id, requested, fresh,
                                      self._totals.get(thread_id), aggregate),
        )

    def resume(self, launch_id, thread_id, turn_id, requested, *, prior, baseline, confirmed):
        """Reconnect to a host-confirmed turn using its ledger row and original pre-turn totals.

        The saved usage is a floor until the host supplies a current cumulative
        snapshot. A different turn requires a new launch and bind().
        """
        for key in (launch_id, thread_id, turn_id):
            _identifier(key)
        requested = _settings(requested)
        before = _counters(baseline)
        receipt = _object(_object(prior).get("host_thread"))
        fresh, aggregate = receipt.get("fresh"), prior.get("aggregate")
        if (confirmed is not True or self._scope != "task" or thread_id in self._last_launch
                or prior.get("launch_id") != launch_id or prior.get("status") not in ("running", "unresolved")
                or prior.get("requested") != requested or type(prior.get("mismatch")) is not bool
                or type(fresh) is not bool or type(aggregate) is not bool or (fresh and any(before.values()))
                or not {"usage", "observed", "accepted"} <= prior.keys()
                or receipt != self._receipt(launch_id, thread_id, turn_id, requested, fresh, before, aggregate)):
            raise ValueError("expected a confirmed matching in-flight turn and original baseline")
        observed = _settings(prior["observed"], partial=True) if prior["observed"] is not None else None
        usage = prior["usage"]
        if usage is not None:
            if set(_object(usage)) != set(_COUNTERS):
                raise ValueError("expected complete host adapter counters")
            _validate_counters(usage)
            current = {k: before[k] + usage[k] for k in _COUNTERS}
            _validate_counters(current)
        self.bind(launch_id, thread_id, turn_id, requested, accepted=prior["accepted"],
                  fresh=fresh, baseline=None if fresh else baseline, aggregate=aggregate)
        launch = self._launches[launch_id]
        launch["observed"] = observed
        launch["mismatch"] |= prior["mismatch"] or _mismatch(requested, observed)
        if usage is not None:
            self._totals[thread_id] = current
            launch["usage"] = dict(usage)
            self._awaiting_totals.add(launch_id)

    def _active(self, session_id, thread_id, turn_id):
        owner = (_identifier(thread_id), _identifier(turn_id))
        launch = self._launches.get(self._owners.get(owner))
        if session_id != self._session_id or not launch or launch["status"] != "running":
            raise ValueError("event does not belong to an active turn in this session")
        return launch

    def observe(self, session_id, thread_id, turn_id, settings):
        """Record independently observed runtime settings supplied by the host."""
        launch = self._active(session_id, thread_id, turn_id)
        launch["observed"] = _settings(settings, partial=True)
        launch["mismatch"] |= _mismatch(launch["requested"], launch["observed"])

    def _update(self, launch, thread_id, total):
        before = self._totals.get(thread_id)
        try:
            current = _counters(total)
            if before is not None:
                delta = {key: current[key] - before[key] for key in current}
                _validate_counters(delta)
                previous = launch["usage"] or {}
                launch["usage"] = {key: previous.get(key, 0) + n for key, n in delta.items()}
                self._totals[thread_id] = current
                # The last notification may be replayed on reconnect. A
                # duplicate alone cannot certify that the stream is current.
                if current != before:
                    self._awaiting_totals.discard(launch["launch_id"])
        except ValueError:
            self._totals.pop(thread_id, None)
            launch["usage"] = None
            raise

    def receive(self, session_id, notification):
        """Consume a scoped notification and return a copy of the affected report."""
        method = _object(notification).get("method")
        if method not in ("thread/tokenUsage/updated", "model/rerouted", "turn/completed"):
            return None
        params = _object(notification.get("params"))
        thread = params.get("threadId")
        turn = _object(params.get("turn")) if method == "turn/completed" else None
        turn_id = turn.get("id") if turn is not None else params.get("turnId")
        launch = self._active(session_id, thread, turn_id)
        if method == "thread/tokenUsage/updated":
            usage = params.get("tokenUsage")
            self._update(launch, thread, usage.get("total") if isinstance(usage, dict) else None)
        elif method == "model/rerouted":
            launch["mismatch"] = True
            self.observe(session_id, thread, turn_id, {"model": params.get("toModel")})
        else:
            status = turn.get("status")
            if not isinstance(status, str) or status not in _STATUSES:
                raise ValueError("invalid terminal turn status")
            launch["status"] = _STATUSES[status]
            if launch["launch_id"] in self._awaiting_totals:
                # Completion alone cannot turn pre-disconnect counters into a final charge.
                launch["usage"] = None
                self._awaiting_totals.discard(launch["launch_id"])
            if launch["usage"] is None:
                self._totals.pop(thread, None)
        return self.report(launch["launch_id"])

    def report(self, launch_id):
        """Expose only binding, status and accounting evidence."""
        if _identifier(launch_id) not in self._launches:
            raise ValueError("unknown launch")
        return deepcopy(self._launches[launch_id])

    def settlement(self, launch_id):
        """Return the ledger payload. Running records are for reconciliation only."""
        record = self.report(launch_id)
        del record["requested"]
        if launch_id in self._awaiting_totals:
            record["usage"] = None
        return record
