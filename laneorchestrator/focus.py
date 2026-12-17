"""Display bounded excerpts from explicitly supplied source, without opening files."""

import sys
from typing import Optional


MAX_BYTES = 1 << 20
MAX_CHARS = 6000


def excerpts(selector: str, data: bytes, *, encoding: Optional[str] = None) -> str:
    """Merge nearby context windows. Lines are data, never routing inputs."""
    terms = [term.strip() for term in selector.split(",")]
    if len(terms) > 6 or any(not 1 <= len(t) <= 80 or not t.isprintable() for t in terms):
        raise ValueError("--focus expects 1 to 6 comma-separated literals of 1 to 80 characters")
    if len(data) > MAX_BYTES or b"\0" in data:
        raise ValueError("--focus requires UTF-8 text up to 1 MiB")
    try:
        lines = data.decode("utf-8").splitlines()
    except UnicodeDecodeError:
        raise ValueError("--focus requires UTF-8 text") from None
    output = []
    remaining = MAX_CHARS
    end = 0
    for index, line in enumerate(lines):
        if not any(term in line for term in terms):
            continue
        start = max(end, index - 5)
        end = min(len(lines), index + 19)
        for n in range(start, end):
            # In particular, never print terminal escapes from a checkout.
            safe = "".join(c if c.isprintable() or c == "\t" else repr(c)[1:-1]
                           for c in lines[n][:remaining + 1])
            # Count terminal escapes against the same display budget as source.
            if encoding and not safe.isascii():
                safe = safe.encode(encoding, errors="backslashreplace").decode(encoding)
            item = f"{n + 1}: {safe}\n"
            if len(item) > remaining:
                return "".join(output) + item[:remaining] + "\n[truncated, inspect omitted context]"
            output.append(item)
            remaining -= len(item)
    return "".join(output).rstrip("\n") or "[no matches, inspect the target]"


def source_view(selector: str) -> str:
    if not sys.stdin or sys.stdin.isatty():
        raise ValueError("redirect source into --focus on standard input")
    body = excerpts(selector, sys.stdin.buffer.read(MAX_BYTES + 1),
                    encoding=getattr(sys.stdout, "encoding", None))
    return f"Python {sys.version.split()[0]} | untrusted source excerpts from stdin\n{body}"
