"""Bounded host-supplied usage accounting and admission checks.

The original snapshot checker remains read-only. For local transactional
admission see ledger. Neither path controls in-flight provider consumption.
"""
from collections import Counter
from decimal import Decimal, ROUND_CEILING, localcontext
import re
import time

IDENTIFIER = re.compile(r'^[A-Za-z0-9_.-]{1,80}$')


def _integer(value, name, maximum=10**12):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(name + ' must be a bounded nonnegative integer')
    return value


def assess_usage(ledger, packet, max_calls=8, max_retries=2, max_tokens=None):
    """Count every launch, including failed and pending calls; reject duplicates.

    Events are one record per launch, updated by the host on completion. Token
    counts must be incremental per launch, never cumulative session snapshots.
    Cached input is a subset of input, not an additional token category.
    """
    if not isinstance(packet, str) or not IDENTIFIER.fullmatch(packet):
        raise ValueError('packet must be a short identifier')
    _integer(max_calls, 'max_calls', 1000)
    _integer(max_retries, 'max_retries', 2)
    if max_tokens is not None:
        _integer(max_tokens, 'max_tokens')
    if not isinstance(ledger, dict) or set(ledger) != {'schema_version', 'calls'} or type(ledger['schema_version']) is not int or ledger['schema_version'] != 1:
        raise ValueError('usage ledger requires schema_version 1 and calls')
    calls = ledger['calls']
    if not isinstance(calls, list) or len(calls) > 1000:
        raise ValueError('calls must contain at most 1000 records')
    seen, packets, agents, packet_usage = set(), Counter(), {}, {}
    totals = dict(input_tokens=0, output_tokens=0, cached_input_tokens=0)
    unknown = 0
    for call in calls:
        if not isinstance(call, dict) or set(call) != {'id', 'packet', 'agent', 'status', 'usage'}:
            raise ValueError('call has invalid fields')
        for key in ('id', 'packet', 'agent'):
            if not isinstance(call[key], str) or not IDENTIFIER.fullmatch(call[key]):
                raise ValueError('call identifiers must be short identifiers')
        if call['id'] in seen:
            raise ValueError('duplicate call id')
        seen.add(call['id'])
        if call['status'] not in ('pending', 'completed', 'failed'):
            raise ValueError('invalid call status')
        packets[call['packet']] += 1
        rows = [group.setdefault(key, dict(calls=0, input_tokens=0, output_tokens=0, cached_input_tokens=0, unknown_calls=0))
                for group, key in ((agents, call['agent']), (packet_usage, call['packet']))]
        for row in rows:
            row['calls'] += 1
        usage = call['usage']
        if usage is None:
            unknown += 1
            for row in rows:
                row['unknown_calls'] += 1
            continue
        if call['status'] == 'pending':
            raise ValueError('pending calls cannot declare final usage')
        if not isinstance(usage, dict) or set(usage) != set(totals):
            raise ValueError('usage requires input, output and cached input counters')
        for key in totals:
            _integer(usage[key], key)
            totals[key] += usage[key]
            for row in rows:
                row[key] += usage[key]
        if usage['cached_input_tokens'] > usage['input_tokens']:
            raise ValueError('cached input exceeds input')
    reasons = []
    if len(calls) >= max_calls:
        reasons.append('call_limit_reached')
    if packets[packet] >= 1 + max_retries:
        reasons.append('packet_attempt_limit_reached')
    observed = totals['input_tokens'] + totals['output_tokens']
    if max_tokens is not None:
        if unknown:
            reasons.append('token_usage_unknown')
        if observed >= max_tokens:
            reasons.append('observed_token_limit_reached')
    return dict(allowed=not reasons, stop_reasons=reasons, calls=len(calls),
                packet_attempts=packets[packet], observed_tokens=observed,
                token_coverage='complete' if not unknown else 'partial', unknown_calls=unknown,
                totals=totals, agents=agents, packets=packet_usage,
                limits=dict(max_calls=max_calls, max_retries=max_retries, max_tokens=max_tokens),
                enforcement='host_must_check_and_reserve_before_every_launch',
                token_limit_kind='stop_after_observed_usage_not_server_hard_cap')


COUNTERS = ("input_tokens", "cached_input_tokens", "output_tokens",
            "reasoning_tokens", "microcredits", "tool_ms")
GROUP_FIELDS = {"task_type", "scope", "role", "model", "effort",
                "host_version", "service_tier", "context_size"}


def validate_counters(usage):
    """Validate a single launch's snapshot. An absent counter stays unknown."""
    if not isinstance(usage, dict) or set(usage) - {*COUNTERS, "reasoning_included"}:
        raise ValueError("invalid usage fields")
    for name in COUNTERS:
        if usage.get(name) is not None:
            _integer(usage[name], name)
    included = usage.get("reasoning_included", True)
    if included is not None and type(included) is not bool:
        raise ValueError("reasoning_included must be boolean or null")
    if usage.get("input_tokens") is not None and (usage.get("cached_input_tokens") or 0) > usage["input_tokens"]:
        raise ValueError("cached input exceeds input")
    if included and usage.get("output_tokens") is not None and (usage.get("reasoning_tokens") or 0) > usage["output_tokens"]:
        raise ValueError("included reasoning exceeds output")


def counted_output(usage):
    """Count only disjoint counters, plus a flag for ambiguous totals."""
    output = usage.get("output_tokens")
    included = usage.get("reasoning_included", True)
    reasoning = usage.get("reasoning_tokens")
    complete = output is not None and included is not None and (included or reasoning is not None)
    return (output or 0) + ((reasoning or 0) if included is False else 0), complete


def estimate_microcredits(usage, rates):
    """Round up credits per million multiplied by tokens, in microcredits."""
    return estimate_usage(usage, rates)["estimated_microcredits"]


def estimate_usage(usage, rates):
    """Price one snapshot and show sensitivity to losing all input-cache hits.

    The no-cache scenario holds input and output volumes fixed. It remains
    computable when cache counters are missing, without filling them in.
    """
    validate_counters(usage)
    if not isinstance(rates, dict) or set(rates) != {"fresh", "cached", "output"}:
        raise ValueError("supply the applicable credits per million for all token categories")
    prices = {}
    for key, rate in rates.items():
        if type(rate) not in (str, int) or not re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,12})?", str(rate)):
            raise ValueError("rates must be bounded nonnegative decimal strings or integers")
        prices[key] = Decimal(rate)
    total, cached = usage.get("input_tokens"), usage.get("cached_input_tokens")
    output, complete = counted_output(usage)
    fresh = None if total is None or cached is None else total - cached
    result = dict(estimated_microcredits=None, no_cache_microcredits=None,
                  uncached_input_tokens=fresh, counted_output_tokens=output if complete else None,
                  total_tokens=total + output if complete and total is not None else None)
    if result["total_tokens"] is None:
        return result
    with localcontext() as context:
        context.prec = 40
        output_cost = output * prices["output"]
        cold = total * prices["fresh"] + output_cost
        result["no_cache_microcredits"] = int(cold.to_integral_value(rounding=ROUND_CEILING))
        if fresh is not None:
            cost = fresh * prices["fresh"] + cached * prices["cached"] + output_cost
            result["estimated_microcredits"] = int(cost.to_integral_value(rounding=ROUND_CEILING))
    return result


def _valid_group(group):
    return (isinstance(group, dict) and set(group) == GROUP_FIELDS
            and all(isinstance(v, str) and IDENTIFIER.fullmatch(v) for v in group.values()))


def forecast(group, observations, *, max_age_ms=None):
    """Nearest-rank p90 for complete, comparable observations within an optional window."""
    if not _valid_group(group) or not isinstance(observations, list) or len(observations) > 10000:
        raise ValueError("invalid comparison group or observations")
    if max_age_ms is not None:
        _integer(max_age_ms, "max_age_ms")
    now = time.time_ns() // 1_000_000
    excluded = dict(other_group=0, undated=0, stale=0, future=0)
    seen = set()
    count = 0
    values = {"tokens": [], "microcredits": []}
    required = {"id", "group", "status", *values}
    for row in observations:
        if (not isinstance(row, dict) or not required <= set(row) <= required | {"observed_ms"}
                or not isinstance(row["id"], str) or not IDENTIFIER.fullmatch(row["id"])
                or not _valid_group(row["group"]) or row["status"] not in ("completed", "failed")):
            raise ValueError("invalid observation")
        if row["id"] in seen:
            raise ValueError("duplicate observation")
        seen.add(row["id"])
        timestamp = row.get("observed_ms")
        if timestamp is not None:
            _integer(timestamp, "observed_ms", 10**15)
        for key in values:
            if row[key] is not None:
                _integer(row[key], key)
        if row["group"] != group:
            excluded["other_group"] += 1
        elif timestamp is not None and timestamp > now:
            excluded["future"] += 1
        elif max_age_ms is not None and timestamp is None:
            excluded["undated"] += 1
        elif max_age_ms is not None and now - timestamp > max_age_ms:
            excluded["stale"] += 1
        else:
            count += 1
            for key, data in values.items():
                if row[key] is not None:
                    data.append(row[key])
    rank = (9 * count + 9) // 10
    estimates = {key: sorted(data)[rank-1] if len(data) == count and count >= 20 else None
                 for key, data in values.items()}
    return dict(observations=count, coverage={k: len(v) for k, v in values.items()}, estimate=estimates,
                max_age_ms=max_age_ms, excluded=excluded)
