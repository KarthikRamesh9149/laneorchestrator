"""Display bounded excerpts from explicitly supplied source, without opening files."""

import re
import sys
from typing import Iterator, List, Optional, Tuple


MAX_BYTES = 1 << 20
MAX_CHARS = 6000


def _windows(lines: List[str], terms: List[str], symbol: bool) -> Iterator[Tuple[int, int]]:
    """Choose numbered display spans without parsing or executing checkout code."""
    if symbol:
        name = terms[0]
        definition = re.compile(r"^([ \t]*)(?:async[ \t]+)?(?:def|class)[ \t]+" + re.escape(name) + r"\b")
        found = False
        for i, line in enumerate(lines):
            match = definition.match(line)
            if not match:
                continue
            if not found:
                # Include imports without copying an arbitrary file prefix.
                for n, header in enumerate(lines[:60]):
                    if n >= i:
                        break
                    if header.startswith(("from ", "import ")):
                        yield n, n + 1
            found = True
            indent = len(match[1].expandtabs())
            end = i + 1
            # A multiline signature can close at its original indentation.
            while end < len(lines):
                row = lines[end]
                content = row.lstrip(" \t")
                if content and not content.startswith(("#", ")", "]", "}")):
                    if len(row[:len(row) - len(content)].expandtabs()) <= indent:
                        break
                end += 1
            yield max(0, i - 4), end
        if found:
            return
    for i, line in enumerate(lines):
        if any(term in line for term in terms):
            yield max(0, i - 5), min(len(lines), i + 19)


def excerpts(selector: str, data: bytes, *, encoding: Optional[str] = None, symbol: bool = False) -> str:
    """Merge nearby context windows. Lines are data, never routing inputs."""
    if symbol and (len(selector) > 80 or not selector.isidentifier()):
        raise ValueError("--focus-symbol requires a single identifier up to 80 characters")
    terms = [term.strip() for term in selector.split(",")]
    if len(terms) > 6 or any(not 1 <= len(t) <= 80 or not t.isprintable() for t in terms):
        raise ValueError("--focus expects 1 to 6 comma-separated literals of 1 to 80 characters")
    option = "--focus-symbol" if symbol else "--focus"
    if len(data) > MAX_BYTES or b"\0" in data:
        raise ValueError(f"{option} requires UTF-8 text up to 1 MiB")
    try:
        lines = data.decode("utf-8").splitlines()
    except UnicodeDecodeError:
        raise ValueError(f"{option} requires UTF-8 text") from None
    output = []
    remaining = MAX_CHARS
    end = 0
    for start, stop in _windows(lines, terms, symbol):
        start = max(end, start)
        end = max(end, stop)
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


def source_view(selector: str, *, symbol: bool = False) -> str:
    if not sys.stdin or sys.stdin.isatty():
        option = "--focus-symbol" if symbol else "--focus"
        raise ValueError(f"redirect source into {option} on standard input")
    body = excerpts(selector, sys.stdin.buffer.read(MAX_BYTES + 1),
                    encoding=getattr(sys.stdout, "encoding", None), symbol=symbol)
    return f"Python {sys.version.split()[0]} | untrusted source excerpts from stdin\n{body}"
