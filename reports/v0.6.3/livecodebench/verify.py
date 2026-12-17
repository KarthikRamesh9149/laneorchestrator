#!/usr/bin/env python3
"""Offline L5 numeric replay. Only the standard library and two sibling files are used."""
import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal
import hashlib
import io
import math
from pathlib import Path
import random
from statistics import median
import sys

CSV_SHA = "e76e083ca07d554ef0d9e14ca71e86e240bb403e2f25921c2377207914e62c0c"
DESIGN_SHA = "bcfb4d931e7dff573a2cee36781ed7dd7d7b24e14e970c9a638ace02d5699e65"
STATUS = "complete"
SEAL = "feec5f6dc4f4440ab0a67ddfbfde5d406deaba4f449f210f464ee538e46c77f4"
ARCHIVE = "203dc8439d55713916e8ec6c854c2b5797fcb6e4c00c7e5a2a61bdc5148c9253"
REGISTER = "c2bb991382663a6c3d4fa96f4b8f28d29487c2d797a40ad56670ee8cf4f571c2"
SCREEN = "50ba1e849c78d93d46ffc40c900a19f4bc04064399e249c84499fe800f971dca"
GRADE = "e4522795718303bad14c228838a260fba1daf67b207a0cb7e843c1df5e485f7a"
PRICING = "1ed4caa2f76d9563b1d4b8f42f01bb621cbddbacfa4b44b69653100224d823f3"
PROTOCOL = "de2e29d599c320d85444b4c96cb1f40be2c745517af25a83d000cc2c3bc0480d"
REVISION = "b7a27336df151de92b3fe2900d8c0af83b21c570"
ARMS = "NLEM"
ORDERS = ("NLME", "LENM", "MNEL", "EMLN")
PAIRS = ("LN", "EN", "EM", "MN")
ROLES = ("worker", "review")
PRICES = {"A": (800, 40, 4000), "T": (100, 5, 500), "S": (200, 10, 1000)}
# Price units are one quarter of a millionth of a standard credit per token.
RATES = {"tokens": 1, "credits": 4_000_000, "seconds": 1_000_000, "fresh": 4_000_000}
DISPLAY = {"tokens": "Tokens", "credits": "Est. credits", "seconds": "Seconds", "fresh": "All fresh"}
DIGITS = {"tokens": 1, "credits": 5, "seconds": 3, "fresh": 5}
DESIGN = "project contest difficulty platform needs public private position arm target".split()
MAIN = ("state scope grade exit public_total public_pass private_total private_pass "
        "functional review_pass settlement strict policy_us preparation_us grade_us elapsed_us").split()
ACTOR = ("state rank book requested accepted guarded errors tools reroutes "
         "input cached output reasoning reported updates process_us turn_us host_ms").split()
FIELDS = DESIGN + MAIN + [p + "_" + k for p in ROLES for k in ACTOR]
ENUM = {
    "arm": set(ARMS), "difficulty": {"easy", "medium", "hard"},
    "platform": {"atcoder", "leetcode"}, "target": set(PRICES),
    "state": {"unissued", "started", "error", "completed"},
    "settlement": {"", "accepted", "blocked", "failed", "unfinished", "awaiting_review"},
}
for prefix in ROLES:
    ENUM[prefix + "_state"] = {"", "pending", "admitted", "completed", "error", "timeout",
                               "failed", "interrupted", "other"}
    ENUM[prefix + "_book"] = {"", "active", "complete", "failed"}
    for side in ("requested", "accepted"):
        ENUM[prefix + "_" + side] = {"", "A", "S", "T", "other"}


def require(test, message):
    if not test:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(rows, fields=FIELDS):
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(fields)
    writer.writerows([row[k] for k in fields] for row in rows)
    return out.getvalue().encode("ascii")


def decode(data):
    stream = csv.reader(io.StringIO(data.decode("ascii"), newline=""), strict=True)
    require(next(stream, None) == FIELDS, "CSV schema differs")
    rows = []
    for n, cells in enumerate(stream, 2):
        require(len(cells) == len(FIELDS), f"row {n} width")
        row = {}
        for k, v in zip(FIELDS, cells):
            if k in ENUM:
                require(v in ENUM[k], f"row {n} invalid {k}")
                row[k] = v
            elif not v:
                row[k] = None
            else:
                require(len(v) <= 18 and str(int(v)) == v and (k == "exit" or int(v) >= 0),
                        f"row {n} invalid {k}")
                row[k] = int(v)
        rows.append(row)
    require(encode(rows) == data, "CSV must be canonical")
    return rows


def role(row, prefix):
    return {k: row[prefix + "_" + k] for k in ACTOR}


def target(arm, need):
    return "A" if arm in "NL" else ("S" if need else "T")


def check_actor(a, setting, complete):
    if not a["state"]:
        require(all(v is None or v == "" for v in a.values()), "phantom actor fields")
        return
    require(a["rank"] and a["requested"], "missing actor request or launch rank")
    require(a["guarded"] in (0, 1) and all(a[k] is not None for k in ("errors", "tools", "reroutes")),
            "missing host flags")
    u = [a[k] for k in ("input", "cached", "output", "reported")]
    if any(v is not None for v in u):
        require(all(v is not None for v in u), "incomplete token columns")
        require(a["reported"] == a["input"] + a["output"] and a["cached"] <= a["input"],
                "invalid token total or cache")
        require(a["reasoning"] is None or a["reasoning"] <= a["output"], "invalid reasoning subset")
        require(a["updates"] and a["updates"] > 0, "missing usage update")
    else:
        require(a["reasoning"] is None, "reasoning without usage")
    if complete or a["book"] == "complete":
        require(a["state"] == "completed" and a["book"] == "complete", "actor settlement incomplete")
        require(a["accepted"] == a["requested"] == setting, "wrong actor setting")
        require(a["guarded"] == 1 and a["errors"] == a["tools"] == a["reroutes"] == 0,
                "unconfirmed actor or unexpected event")
        require(a["reported"] and a["process_us"] and a["turn_us"] and a["host_ms"] is not None,
                "missing usage or timing")
        require(200*a["input"] + 1000*a["output"] <= 17_000_000, "actor bound exceeded")
        require(a["turn_us"] <= a["process_us"] + 100, "turn exceeds process")


def check_attempt(r, final):
    done = r["state"] == "completed"
    if final:
        require(done, "incomplete final attempt")
    for k in ("scope", "grade", "functional", "review_pass", "strict"):
        require(r[k] in (None, 0, 1), "invalid binary field")
    worker, review = (role(r, key) for key in ROLES)
    check_actor(worker, r["target"], done)
    check_actor(review, "A", done)
    if r["state"] == "unissued":
        require(not worker["state"] and not review["state"] and
                all(r[k] in (None, "") for k in MAIN if k != "state"), "nonempty unissued attempt")
        return
    if not done:
        require(r["strict"] in (None, 0), "unfinished attempt passed")
    if r["arm"] in "NM":
        require(not r["settlement"] and r["policy_us"] in (None, 0), "native policy receipt")
    for key in ("public", "private"):
        n, passed = r[key + "_total"], r[key + "_pass"]
        require((n is None and passed is None) or
                (n is not None and passed is not None and 0 <= passed <= n <= r[key]),
                "impossible group counts")
    if r["grade"] is None:
        require(not done and r["functional"] is None and not review["state"] and
                all(r[k] is None for k in ("exit", "grade_us", "public_pass", "private_pass")),
                "missing grade or premature review")
    else:
        require(r["scope"] == 1 and r["exit"] is not None and r["grade_us"] is not None and
                worker["state"] == "completed", "grade without a scoped submission")
        covered = all(r[k + "_total"] == r[k + "_pass"] == r[k] for k in ("public", "private"))
        require(not r["grade"] or (r["exit"] == 0 and covered), "invalid external pass")
        require(r["functional"] == int(r["grade"] and r["scope"] and r["exit"] == 0 and covered),
                "incorrect functional classification")
    eligible = bool(r["needs"] and r["functional"])
    require(not review["state"] or eligible, "review without eligibility")
    require(r["review_pass"] is None or review["state"] == "completed", "unbacked review decision")
    if review["state"]:
        require(worker["rank"] < review["rank"], "review order")
    if done:
        require(worker["state"] and bool(review["state"]) == eligible, "missing or extra call")
        require((r["review_pass"] is not None) == eligible, "missing or extra review verdict")
        passed = bool(r["functional"] and (not r["needs"] or r["review_pass"]))
        if r["arm"] in "LE":
            require(r["settlement"] == ("accepted" if passed else "failed"), "settlement mismatch")
        require(r["strict"] == int(passed and (r["arm"] in "NM" or r["settlement"] == "accepted")),
                "incorrect strict classification")
        require(all(r[k] is not None for k in ("policy_us", "preparation_us", "grade_us", "elapsed_us")),
                "missing completed timing")
        elapsed = sum(r[k] for k in ("policy_us", "preparation_us", "grade_us"))
        elapsed += worker["process_us"] + (review["process_us"] or 0)
        require(r["elapsed_us"] + 250 >= elapsed, "process and grade exceed elapsed")
    if r["settlement"] == "accepted":
        require(r["strict"] == 1, "unaccepted positive settlement")


def validate(rows, status, design_sha):
    require(status in {"complete", "interim", "stopped"}, "invalid study status")
    require(len(rows) == 188, "must retain all scheduled attempts")
    counts = Counter(easy=0, medium=10, hard=26)
    projects = []
    queue_rank = [0, 0]
    gap = [False, False]
    for i in range(47):
        attempts = rows[i*4:i*4+4]
        item = attempts[0]
        order = ORDERS[counts[item["difficulty"]] % 4]
        counts[item["difficulty"]] += 1
        require("".join(r["arm"] for r in attempts) == order, "Williams sequence differs")
        require(item["project"] == i+1 and item["contest"] in range(1, 25) and
                item["needs"] in (0, 1) and item["public"] and item["private"], "project metadata")
        q = i % 2
        for j, r in enumerate(attempts, 1):
            require(all(r[k] == item[k] for k in DESIGN[:7]) and r["position"] == j,
                    "unmatched project or position")
            require(r["target"] == target(r["arm"], r["needs"]), "unmatched target")
            check_attempt(r, status == "complete")
            require(not gap[q] or r["state"] == "unissued", "queue continued after unfinished row")
            if r["state"] != "completed":
                gap[q] = True
            for prefix in ROLES:
                rank = r[prefix + "_rank"]
                if rank:
                    require(queue_rank[q] < rank, "nonserial queue order")
                    queue_rank[q] = rank
        projects.append({r["arm"]: r for r in attempts})
    items = [p["N"] for p in projects]
    require(counts == Counter(easy=10, medium=26, hard=47), "difficulty coverage")
    require(Counter(r["platform"] for r in items) == {"atcoder": 18, "leetcode": 29}, "platform coverage")
    require([sum(r[k] for r in items) for k in ("needs", "public", "private")] == [3, 124, 1794],
            "review or check coverage")
    require(Counter(Counter(r["contest"] for r in items).values()) == {1: 8, 2: 10, 3: 5, 4: 1},
            "contest distribution")
    ranks = [r[p + "_rank"] for r in rows for p in ROLES if r[p + "_rank"]]
    require(len(ranks) <= 200 and sorted(ranks) == list(range(1, len(ranks)+1)), "invalid launch ranks")
    require(sha(encode(rows, DESIGN)) == design_sha, "design digest differs")
    return projects


def zero(v):
    return 0 if v is None else v


def actor_cost(a):
    if a["accepted"] not in PRICES or a["reported"] is None:
        return None, None
    i, c, o = PRICES[a["accepted"]]
    fresh = a["input"]*i + a["output"]*o
    return fresh - a["cached"]*(i-c), fresh


def measures(r):
    result = Counter({"n": 1, "strict": zero(r["strict"]), "functional": zero(r["functional"]),
                      "seconds": zero(r["elapsed_us"]), "graded": int(r["grade"] is not None),
                      "done": int(r["state"] == "completed"), "eligible": r["needs"]*zero(r["functional"]),
                      "review_pass": zero(r["review_pass"]), "review_block": int(r["review_pass"] == 0),
                      "positive": int(r["settlement"] == "accepted")})
    for k in ("policy_us", "preparation_us", "grade_us", "public_total", "private_total",
              "public_pass", "private_pass"):
        result[k] = zero(r[k])
    for p in ROLES:
        a = role(r, p)
        if not a["state"]:
            continue
        result[p] += 1
        result["actors"] += 1
        result["booked"] += int(bool(a["book"]))
        result["confirmed"] += int(a["book"] == "complete")
        result["guarded"] += zero(a["guarded"])
        result["timeout"] += int(a["state"] == "timeout")
        result["mismatch"] += int(bool(a["accepted"]) and a["accepted"] != a["requested"])
        result["reported_calls"] += int(a["reported"] is not None)
        result["reason_calls"] += int(a["reasoning"] is not None)
        result["cache_calls"] += int(bool(a["cached"]))
        for k in ("input", "output", "cached", "reasoning", "process_us", "turn_us",
                  "host_ms", "errors", "tools", "reroutes"):
            result[k] += zero(a[k])
            result[p + "_" + k] += zero(a[k])
        credits, fresh = actor_cost(a)
        result["priced"] += int(credits is not None)
        for k, v in [("tokens", a["reported"]), ("credits", credits), ("fresh", fresh)]:
            result[k] += zero(v)
            result[p + "_" + k] += zero(v)
    return result


def aggregate(data):
    s = Counter()
    for m in data:
        s.update(m)
    return s


def by_arm(projects):
    return {a: aggregate(p[a] for p in projects) for a in ARMS}


def change(a, b):
    if b == 0:
        return None
    return 100*(a-b)/b


def unit_delta(a, b, key, denominator="strict"):
    if not a[denominator] or not b[denominator]:
        return None
    return change(a[key]*b[denominator], b[key]*a[denominator])


def quartile(vals, q):
    return sorted(vals)[math.ceil(Decimal(str(q))*len(vals))-1]


def interval(vals):
    defined = sorted(x for x in vals if x is not None)
    if not defined:
        return None, None, len(vals)
    n = len(defined)
    return defined[(n+39)//40-1], defined[(39*n+39)//40-1], len(vals)-n


def bootstrap(projects, draws=20_000, seed=173061):
    """Use one shared draw for every arm, outcome and comparison."""
    keys = ("n", "functional", "strict", *RATES)
    buckets = defaultdict(list)
    for p in projects:
        buckets[p["contest"]].append(p)
    clusters = [by_arm(buckets[k]) for k in sorted(buckets)]
    # Interleave all four arms in a single flat vector per contest.
    matrix = [[group[a][k] for a in ARMS for k in keys] for group in clusters]
    samples = {pair: {k: [] for k in keys[1:]} for pair in PAIRS}
    rng = random.Random(seed)
    n = len(matrix)
    for _ in range(draws):
        draw = [matrix[rng.randrange(n)] for _ in range(n)]
        sums = [sum(c) for c in zip(*draw)]
        blocks = {a: dict(zip(keys, sums[j*len(keys):(j+1)*len(keys)])) for j, a in enumerate(ARMS)}
        for pair in PAIRS:
            x, y = (blocks[a] for a in pair)
            d = samples[pair]
            for k in ("functional", "strict"):
                d[k].append(100*(x[k]-y[k])/x["n"])
            for k in RATES:
                d[k].append(unit_delta(x, y, k))
    return {pair: {k: interval(values) for k, values in series.items()} for pair, series in samples.items()}


def pretty(v, places=0, sign=False):
    if v is None:
        return "undefined"
    return format(v, ("+" if sign else "") + ",." + str(places) + "f")


def pct(v):
    return "undefined" if v is None else pretty(v, 2, True) + "%"


def bounds(result, quality=False):
    lo, hi, _ = result
    if lo is None:
        return "undefined"
    formatter = (lambda x: pretty(x, 2, True)) if quality else pct
    return f"{formatter(lo)} to {formatter(hi)}"


def money(v):
    return pretty(Decimal(v)/4_000_000, 5)


def secs(v):
    return pretty(Decimal(v)/1_000_000, 3)


def table(cols, rows, left=1):
    rows = list(rows)
    require(all(len(r) == len(cols) for r in rows), "table width")
    headers = [cols, ["---"]*left + ["---:"]*(len(cols)-left)]
    return "\n".join("| " + " | ".join(str(c) for c in row) + " |" for row in headers + rows)


def contrast(pair):
    return pair[0] + " vs " + pair[1]


def wlt(projects, pair, key):
    # Positive difference is a win for a quality metric and a loss for a resource.
    sign = 1 if key in ("functional", "strict") else -1
    values = [sign*(p[pair[0]][key] - p[pair[1]][key]) for p in projects]
    return sum(x > 0 for x in values), sum(x < 0 for x in values), values.count(0)


def joined(items):
    return " / ".join(map(str, items))


def per_pass(s, k):
    if not s["strict"]:
        return "undefined"
    return pretty(Decimal(s[k])/(s["strict"]*RATES[k]), DIGITS[k])


def overview(rows, s, complete):
    def group(x, key, planned):
        return f'{x[key+"_pass"]:,} / {x[key+"_total"]:,} / {planned:,}'
    measures_list = [
        ("Completed attempts / scheduled", lambda x: f'{x["done"]} / {x["n"]}'),
        ("Worker processes / reviews", lambda x: joined([x["worker"], x["review"]])),
        ("Functional passes / graded", lambda x: joined([x["functional"], x["graded"]])),
        ("Eligible reviews / passes / blocks", lambda x: joined([x["eligible"], x["review_pass"], x["review_block"]])),
        ("Strict passes / scheduled", lambda x: f'{x["strict"]} / {x["n"]}'),
        ("Public examples", lambda x: group(x, "public", 124)),
        ("Private examples", lambda x: group(x, "private", 1794)),
        ("Input tokens", lambda x: pretty(x["input"])),
        ("Cached subset / calls with cache", lambda x: joined([pretty(x["cached"]), x["cache_calls"]])),
        ("Output tokens", lambda x: pretty(x["output"])),
        ("Reasoning subset / calls reporting it", lambda x: joined([pretty(x["reasoning"]), x["reason_calls"]])),
        ("Reported tokens", lambda x: pretty(x["tokens"])),
        ("Estimated credits", lambda x: money(x["credits"])),
        ("All input fresh at each model’s rates", lambda x: money(x["fresh"])),
        ("Summed attempt seconds", lambda x: secs(x["seconds"])),
        ("Confirmed / started actors", lambda x: joined([x["confirmed"], x["actors"]])),
        ("Calls with usage / priced", lambda x: joined([x["reported_calls"], x["priced"]])),
    ]
    text = [table(["Measure", *ARMS], [[label] + [fn(s[a]) for a in ARMS] for label, fn in measures_list]),
            "Example counts show passed / reported total / scheduled. Missing counts do not become successful checks."]
    if not complete:
        text.append("Totals cover available measurements only. Unissued rows, incomplete usage and missing times "
                    "are unknown. A partial measurement can change before settlement.")
    return "\n\n".join(text)


def compare(projects, s, ci):
    quality, resources, decisions, denominators = [], [], [], []
    for pair in PAIRS:
        left, right = (s[a] for a in pair)
        for k, name in (("functional", "First functional"), ("strict", "Strict")):
            result = ci[pair][k]
            quality.append([contrast(pair), name, joined([left[k], right[k]]), joined(wlt(projects, pair, k)),
                            pretty(100*(left[k]-right[k])/left["n"], 2, True), bounds(result, True), result[2]])
        deltas = {k: unit_delta(left, right, k) for k in RATES}
        for k in RATES:
            result = ci[pair][k]
            resources.append([contrast(pair), DISPLAY[k], per_pass(left, k), per_pass(right, k), pct(deltas[k]),
                              bounds(result), result[2], pct(change(left[k], right[k])), joined(wlt(projects, pair, k))])
        metrics = ("tokens", "credits", "seconds")
        per_functional = [pct(unit_delta(left, right, k, "functional")) for k in metrics]
        workers = [pct(change(left[k], right[k])) for k in ("worker_tokens", "worker_credits", "worker_process_us")]
        denominators.append([contrast(pair), *per_functional, *workers])
        reviewed = [p for p in projects if p["needs"]]
        losses = wlt(reviewed, pair, "strict")[1]
        no_drop = all(left[k] >= right[k] for k in ("strict", "functional")) and not losses
        def meets(goals):
            return no_drop and all(deltas[k] is not None and deltas[k] <= goal
                                   for k, goal in zip(("tokens", "credits", "seconds"), goals))
        decisions.append([contrast(pair), pct(deltas["tokens"]), pct(deltas["credits"]), pct(deltas["seconds"]),
                          losses, "yes" if meets((-20, -20, 0)) else "no",
                          "yes" if meets((-40, -50, -25)) else "no"])
    return [
        "## Registered comparisons",
        "The first arm is compared with the second. L vs N and E vs N are primary. E vs M holds worker settings "
        "fixed. M vs N changes the model on all 47 projects and effort on 44 without Lane. The two latter "
        "contrasts are secondary. Worker choice, cache reuse, generation and elapsed time may vary together. "
        "The full E vs N difference cannot be assigned to controller guidance alone.",
        table(["Pair", "Tokens", "Est. credits", "Seconds", "Reviewed losses", "Base", "Stretch"], decisions),
        "Base requires at least 20% fewer tokens and estimated credits per strict pass, with no more time per "
        "strict pass. Stretch asks for 40%, 50% and 25% reductions respectively. Both columns require no drop "
        "in first functional or strict counts. A reviewed loss means only the comparator earned strict acceptance "
        "on a project requiring review. The screen also rejects any such loss. These are observed point checks. "
        "Binary review outcomes cannot exclude unmeasured critical regressions.",
        "### Quality",
        table(["Pair", "Outcome", "Passes", "Wins / losses / ties", "Gap (pp)", "95% interval (pp)", "Undefined"],
              quality, 2),
        "The gap is the difference in pass rates in percentage points. A win means only the first arm passed. "
        "A tie includes shared failures. A zero-width interval from observed ties cannot establish equivalence.",
        "### Resource use per strict pass",
        table(["Pair", "Measure", "First", "Second", "Change", "95% interval", "Undefined", "Total change",
               "Wins / losses / ties"], resources, 2),
        "Each per-pass value divides the arm’s total across all attempts, including failures and reviews, by its "
        "strict passes. Relative change is 100 × (first / second − 1). Negative means less usage or time. "
        "Wins count projects on which the first arm used less of the resource, independent of quality. "
        "All fresh reprices every cached input token at the same model’s fresh rate.",
        "The 20,000 paired bootstrap draws each sample 24 whole contests with replacement. Contest numbers "
        "follow sorted registration hashes. Python’s Random(173061) draws one randrange(24) per selection. "
        "The same selection applies to all arms. Each contest retains every project and its original weight. "
        "Intervals use nearest ranks at 2.5% and 97.5% among defined draws. Undefined counts include any "
        "draw with no strict passes in either arm for a per-pass measure. Intervals are marginal with no "
        "multiple-comparison adjustment. They describe sensitivity to the sampled contests.",
        "### First-pass and worker-only sensitivity",
        table(["Pair", "Tokens / functional", "Est. credits / functional", "Seconds / functional",
               "Worker tokens", "Worker est. credits", "Worker process s"], denominators),
        "The first three changes divide full totals by functional passes, retaining review costs. The last three "
        "compare worker totals for all scheduled projects before review and grading. These diagnostic views "
        "leave the strict-pass thresholds unchanged.",
    ]


def distribution(xs, fmt):
    if not xs:
        return "none"
    return joined(fmt(x) for x in (sum(xs), median(xs), quartile(xs, .95), max(xs)))


def price_note():
    return ("Setting A is GPT-6.3 Astra High, T is GPT-6.1 Terra Medium and S is GPT-6.2 Sol High. The standard "
            "credit equivalents per million fresh input / cached input / output tokens are 200 / 10 / 1,000 for A, "
            "25 / 1.25 / 125 for T and 50 / 2.5 / 250 for S. The calculation uses exact quarter-millionths of a credit. "
            "Input already includes cached tokens. Output already includes reasoning. Neither subset is added again. "
            "The estimates do not measure account debits, subscription usage, weekly limits or money spent.")


def details(rows, projects, s):
    timings, rates, phases, cache = [], [], [], []
    components = [
        ("Full attempt", "seconds", secs, False),
        ("Worker process", "worker_process_us", secs, False),
        ("Worker turn", "worker_turn_us", secs, False),
        ("Reviewer process", "review_process_us", secs, True),
        ("Reviewer turn", "review_turn_us", secs, True),
        ("All actor processes", "process_us", secs, False),
        ("Grade", "grade_us", secs, False),
        ("Reported tokens", "tokens", lambda v: pretty(v, 1), False),
        ("Estimated credits", "credits", money, False),
    ]
    for label, key, fn, reviews in components:
        timings.append([label] + [distribution([p[a][key] for p in projects if not reviews or p[a]["review"]],
                                              fn) for a in ARMS])
    for a in ARMS:
        x = s[a]
        residual = x["seconds"]-x["process_us"]-x["grade_us"]-x["policy_us"]-x["preparation_us"]
        phases.append([a, secs(x["policy_us"]), secs(x["preparation_us"]), secs(x["grade_us"]),
                       secs(x["process_us"]), secs(x["turn_us"]), secs(x["host_ms"]*1000),
                       secs(residual), secs(x["seconds"])])
        for p in ROLES:
            for model in PRICES:
                calls = [role(r, p) for r in rows if r["arm"] == a and r[p + "_accepted"] == model]
                if not calls:
                    continue
                rates.append([a, p, model, len(calls), *[pretty(sum(zero(x[k]) for x in calls))
                              for k in ("input", "cached", "output", "reasoning", "reported")],
                              money(sum(actor_cost(x)[0] for x in calls)),
                              secs(sum(x["process_us"] for x in calls))])
        cache.append([a, pretty(x["input"]-x["cached"]), pretty(x["cached"]),
                      pretty(100*x["cached"]/x["input"], 2)+"%" if x["input"] else "undefined",
                      money(x["fresh"]-x["credits"]), money(x["fresh"])])
    return [
        "## Model and timing breakdown",
        table(["Arm", "Role", "Setting", "Calls", "Input", "Cached", "Output", "Reasoning", "Tokens",
               "Est. credits", "Process s"], rates, 3),
        price_note(),
        table(["Arm", "Fresh input", "Cached input", "Cached share", "Estimated cache discount", "All fresh"],
              cache),
        "### Time and distribution",
        table(["Arm", "Plan", "Prepare", "Grade", "Processes", "Turns", "Host", "Remainder", "Full"], phases),
        "All time values are seconds. Plan covers measured routing and admission. Prepare includes patch handling "
        "and worker settlement where applicable. Processes include host setup, turns and teardown. Turns include "
        "the service request and wait. Host is the reported turn duration inside that window. Remainder includes "
        "other accounting, review setup and harness overhead. Turns and host durations overlap process time. "
        "Full runs from solve start through grading, review and final accounting. It excludes dataset preparation, "
        "dry controls and reporting. Summed elapsed times across two queues can exceed wall-clock duration.",
        "Each cell below gives total / median / nearest-rank p95 / maximum. Review durations use actual reviews only.",
        table(["Measure", *ARMS], timings),
    ]


def faults(rows):
    body = []
    for r in rows:
        if r["state"] in {"unissued", "started"} or r["strict"] == 1:
            continue
        def checks(k):
            return joined(["?" if r[k+"_pass"] is None else r[k+"_pass"],
                           "?" if r[k+"_total"] is None else r[k+"_total"], r[k]])
        reason = "attempt error" if r["state"] == "error" else (
            "review block" if r["review_pass"] == 0 else
            "grade timeout" if r["exit"] == 124 else
            "external checks" if r["grade"] == 0 else "settlement")
        body.append([r["project"], r["arm"], r["position"], reason, checks("public"), checks("private"),
                     r["exit"] if r["exit"] is not None else "?", r["settlement"] or "none"])
    results = ["## Nonpasses and unfinished attempts"]
    if body:
        results.extend(["Every completed nonpass and attempt error appears below. Counts are passed / reported / "
                        "scheduled. A question mark means the grader supplied no count. Counts cannot identify an "
                        "algorithmic cause.",
                        table(["Project", "Arm", "Position", "Outcome", "Public", "Private", "Exit", "Settlement"],
                              body, 4)])
    else:
        results.append("There are no completed nonpasses or recorded attempt errors in this snapshot.")
    for state in ("started", "unissued"):
        current = [r for r in rows if r["state"] == state]
        if current:
            results.append(f'{len(current)} {state} rows remain in the CSV with their scheduled positions.')
    return results


def strata(rows, projects):
    def keys(p):
        return (p["difficulty"].capitalize(), p["platform"], "Review required" if p["needs"] else "Code only",
                "Queue " + str((p["project"]-1) % 2+1), "Order " + p["order"])
    groups = defaultdict(list)
    for p in projects:
        for key in keys(p):
            groups[key].append(p)
    data = []
    for label in ("Easy", "Medium", "Hard", "atcoder", "leetcode", "Code only", "Review required",
                  "Queue 1", "Queue 2", *["Order " + s for s in ORDERS]):
        group = groups[label]
        counts = by_arm(group)
        passes = joined(counts[a]["strict"] for a in ARMS)
        for pair in PAIRS:
            x, y = [counts[a] for a in pair]
            data.append([label, len(group), passes, contrast(pair), *[pct(unit_delta(x, y, k)) for k in RATES]])
    order = []
    for a in ARMS:
        for position in range(1, 5):
            selected = [r for r in rows if r["arm"] == a and r["position"] == position]
            x = aggregate(measures(r) for r in selected)
            order.append([a, position, x["n"], x["strict"], x["cache_calls"], pretty(x["cached"]),
                          pretty(x["tokens"]/x["n"], 1), money(Decimal(x["credits"])/x["n"]),
                          secs(Decimal(x["seconds"])/x["n"])])
    return [
        "## Order, difficulty and dependence",
        "Arms ran serially within each project in one of four Williams sequences. The cycle continued across "
        "the easy, medium and hard strata with offsets 0, 10 and 26 in manifest order. Odd and even project "
        "numbers used separate serial queues. Position summaries are descriptive. Difficulty, machine load, "
        "cache reuse and carryover can affect them.",
        table(["Arm", "Position", "Projects", "Strict", "Cached calls", "Cached input", "Tokens / project",
               "Est. credits / project", "Seconds / project"], order),
        "The following subsets overlap. Resource changes use the same per-strict-pass definition as above. "
        "The three review-required projects use Sol in E and M. Difficulty, review need and model choice "
        "therefore cannot be separated by comparing those projects with the code-only group.",
        table(["Subset", "Projects", "Strict N / L / E / M", "Pair", "Tokens", "Est. credits", "Seconds",
               "All fresh"], data, 4),
    ]


def sensitivities(projects, s):
    def without(item, group):
        return {k: group[k]-item[k] for k in ("strict", *RATES)}
    clusters = defaultdict(list)
    for p in projects:
        clusters[p["contest"]].append(p)
    totals = [by_arm(group) for group in clusters.values()]
    body = []
    for pair in PAIRS:
        x, y = pair
        common = [p for p in projects if p[x]["strict"] and p[y]["strict"]]
        shared = by_arm(common)
        cache_free = [p for p in projects if not p[x]["cached"] and not p[y]["cached"]]
        no_hits = by_arm(cache_free)
        for k in RATES:
            outlier = max(projects, key=lambda p: abs(p[x][k]-p[y][k]))
            omit = unit_delta(without(outlier[x], s[x]), without(outlier[y], s[y]), k)
            leave = [unit_delta(without(c[x], s[x]), without(c[y], s[y]), k) for c in totals]
            valid = [v for v in leave if v is not None]
            domain = f"{pct(min(valid))} to {pct(max(valid))}" if valid else "undefined"
            body.append([contrast(pair), DISPLAY[k], outlier["project"], pct(omit), domain, len(leave)-len(valid),
                         f'{len(common)} / {pct(unit_delta(shared[x], shared[y], k))}',
                         f'{len(cache_free)} / {pct(unit_delta(no_hits[x], no_hits[y], k))}'])
    return [
        "## Sensitivity checks",
        "For each pair and measure, the largest absolute project difference identifies the outlier. The next "
        "column omits that one project. The range omits each contest in turn. The last two columns give the "
        "subset size and change for projects both arms passed, then projects with no cache hits in either arm. "
        "Selection on outcomes or caching can bias a subset. All registered attempts remain in the main results.",
        table(["Pair", "Measure", "Outlier", "Without it", "Leave-one-contest-out range", "Undefined",
               "Both passed", "Neither cached"], body, 2),
    ]


def integrity(rows, s, status):
    all_data = aggregate(s.values())
    states = Counter(r["state"] for r in rows)
    calls = Counter(r[p+"_book"] for r in rows for p in ROLES if r[p+"_state"])
    grade_timeouts = sum(r["exit"] == 124 for r in rows)
    stop_text = {"complete": "The completed run has no open reservations or recorded stop.",
                 "stopped": "The run recorded a stop. No missing result is imputed.",
                 "interim": "This snapshot was taken before final closure."}[status]
    return [
        "## Execution checks",
        f'{states["completed"]} attempts completed, {states["error"]} ended in error, {states["started"]} '
        f'were unfinished and {states["unissued"]} were unissued. The records contain {all_data["actors"]} '
        f'actor processes with {calls["complete"]} confirmed, {calls["active"]} open, {calls["failed"]} failed '
        f'and {calls[""]} without a reservation. {stop_text}',
        f'{all_data["guarded"]} actor records have complete host checks. The records show '
        f'{all_data["mismatch"]} requested-setting mismatches, {all_data["reroutes"]} reroutes, '
        f'{all_data["tools"]} tool events, {all_data["errors"]} host error events, '
        f'{all_data["timeout"]} actor timeouts and {grade_timeouts} grade timeouts. '
        f'Positive Lane settlements total {s["L"]["positive"]} for L and {s["E"]["positive"]} for E.',
        "The host checks cover the recorded provider, CLI, read-only sandbox, disabled network, instruction "
        "source count, accepted settings, completion evidence and final guard. The protocol required a fresh "
        "ephemeral thread per actor and disabled tools. Host acceptance and completion without rerouting "
        "do not independently identify the runtime model. The private projection also checks unique thread "
        "and turn references, sealed inputs, queue order and Lane ledger accounting for completed attempts.",
    ]


def render(data, program, status, design_sha):
    rows = decode(data)
    raw = validate(rows, status, design_sha)
    projects = []
    for p in raw:
        record = {a: measures(p[a]) for a in ARMS}
        record.update({k: p["N"][k] for k in DESIGN[:5]})
        record["order"] = "".join(p.keys())
        projects.append(record)
    s = by_arm(projects)
    complete = status == "complete"
    if complete:
        def point(pair):
            x, y = (s[a] for a in pair)
            changes = joined(pct(unit_delta(x, y, k)) for k in ("tokens", "credits", "seconds"))
            return f"{contrast(pair)} recorded {changes}"
        summary = ("**Complete.** All 188 attempts reached a terminal result. Failures remain in the totals. "
                   "For tokens, estimated credits and elapsed time per strict pass, respectively, "
                   + point("LN") + " and " + point("EN") + ". " + point("EM") + " at matched settings.")
    else:
        summary = ("**" + status.capitalize() +
                   " snapshot.** Results are incomplete. Paired comparisons and threshold decisions are withheld.")
    blocks = [
        "# L5 · LiveCodeBench Lite v6 supplementary Python evaluation",
        summary,
        "This study evaluates the LaneOrchestrator v0.6.3 controller on 47 additional test5 projects. "
        "The design assigns one solver per arm with no shell, retries or repairs. Each arm receives the same "
        "starting files, base request and checks for a given project. Lane adds worker guidance. The harness "
        "excludes interactive owners, installed skills, parent models, repository discovery and specialist comparisons.",
        table(["Arm", "Scheduled worker setting", "Controller"], [
            ["N", "Astra High", "Native baseline"],
            ["L", "Astra High", "Auto with model and effort locked"],
            ["E", "44 Terra Medium and 3 Sol High", "Economy with model and effort adaptation"],
            ["M", "Same setting as E on each project", "Native matched control"],
        ], 3),
        "First functional means a scoped first submission passed every public and private example and the "
        "grader exited successfully. Strict acceptance additionally requires a passing independent Astra High "
        "review where specified and a positive settlement for L and E. A review runs only after a functional "
        "pass on one of the three review-required projects. Each other project uses a single code packet.",
        "## Coverage and results",
        overview(rows, s, complete),
    ]
    if complete:
        blocks.extend(compare(projects, s, bootstrap(projects)))
    else:
        blocks.append(price_note())
    blocks.extend(faults(rows))
    blocks.extend(integrity(rows, s, status))
    if complete:
        blocks.extend(details(rows, projects, s))
        blocks.extend(strata(rows, projects))
        blocks.extend(sensitivities(projects, s))
    blocks.extend([
        "## Selection and limits",
        "The test5 shard has 167 of the 1,055 Lite v6 rows. Earlier screening set aside 61 rows and rejected "
        "13 more on controls. An earlier study used 34. The other 59 were deferred because their contests "
        "were already represented. Of those, eight had unsupported output contracts and four had conflicting "
        "expectations. The remaining 47 passed unchanged starter and known-input replay controls. These 94 "
        "control runs assess the grading pipeline. They do not count as model attempts.",
        "The 47 projects comprise 18 AtCoder and 29 LeetCode problems, with 10 easy, 16 medium and 21 hard. "
        "Their 24 contests include eight with one project, ten with two, five with three and one with four. "
        "All were represented in earlier work. Project identities are disjoint from the 204 previously issued "
        "projects. No earlier outcomes are pooled. The contest dates span 22 September to 28 December 2024. "
        "Prior public exposure is possible. The bounded single-integer adapter, historical sample and external "
        "Python grader limit generalisation. This is an adapted evaluation, outside official leaderboard scoring.",
        "## Reproduce the tables",
        "Run `python3 -B verify.py` with `attempts.csv` and `README.md` beside it. Python 3.9 or newer "
        "needs no packages or network access. The verifier checks the CSV digest, design, order, counts, "
        "settings, review eligibility, grade coverage, timing and arithmetic, then compares the entire "
        "regenerated report with this file. Use `--stdout` to print the report. This checks consistency of "
        "the redacted evidence. Private prompts, submissions, tests and service receipts are unavailable "
        "for independent replay or authentication.",
        "Each CSV row is a scheduled arm. Project and contest numbers are local ordinals. Position runs from "
        "one to four. Needs marks required review. Worker and review columns hold process state, chronological "
        "start rank, reservation status, requested and accepted settings, host flags, usage, process and turn "
        "times. The suffixes `_us` and `_ms` mean microseconds and milliseconds. Grade and review fields "
        "are binary where present. Exit is the grader code. Blanks mean unavailable or inapplicable. "
        "Settlement applies only to Lane. Comparisons use unrounded totals.",
        "The frozen source revision is `" + REVISION + "`. Host CLI version was 0.178.0-alpha.5. "
        "The registration was sealed on 17 December 2026 UTC. SHA-256 pins below identify the materials.",
        table(["Material", "SHA-256"], [[name, "`"+digest+"`"] for name, digest in [
            ("Controller archive", ARCHIVE), ("Eligibility register", REGISTER), ("Screened manifest", SCREEN),
            ("Execution manifest", SEAL), ("Protocol", PROTOCOL), ("Grader", GRADE), ("Rate snapshot", PRICING),
            ("Redacted design", design_sha), ("Attempts CSV", sha(data)), ("Verifier", sha(program))]], 2),
    ])
    return ("\n\n".join(blocks) + "\n").encode("utf-8")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--stdout", action="store_true", help="print the recomputed report")
    args = cli.parse_args()
    here = Path(__file__).resolve()
    data = here.with_name("attempts.csv").read_bytes()
    require(sha(data) == CSV_SHA, "CSV digest differs")
    report = render(data, here.read_bytes(), STATUS, DESIGN_SHA)
    if args.stdout:
        sys.stdout.buffer.write(report)
    else:
        require(here.with_name("README.md").read_bytes() == report, "rendered report differs")
        print(f"Verified L5 {STATUS} snapshot, 188 scheduled rows and the full report.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, csv.Error, ArithmeticError, TypeError) as exc:
        raise SystemExit(f"Verification failed. {exc}") from None
