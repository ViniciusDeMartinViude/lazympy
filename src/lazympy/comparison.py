"""Read-only directory comparison and deployment planning."""
from difflib import unified_diff
from fnmatch import fnmatchcase

from .filesystem import redact_secrets
from .mutations import PROTECTED

DEFAULT_EXCLUDES = ("*config*", "*secret*", "*password*", "*token*", "*.pem", "*.key", ".env*")


def excluded(name, patterns=DEFAULT_EXCLUDES):
    return name.casefold() in PROTECTED or any(
        fnmatchcase(name.casefold(), pattern.casefold()) for pattern in patterns
    )


def compare_entries(local, remote, patterns=DEFAULT_EXCLUDES):
    left = {e.name: e for e in local if e.name != ".."}
    right = {e.name: e for e in remote if e.name != ".."}
    result = {}
    for name in sorted(left.keys() | right.keys(), key=str.casefold):
        a, b = left.get(name), right.get(name)
        if excluded(name, patterns):
            state = "X"
        elif a is None:
            state = "R"
        elif b is None:
            state = "L"
        elif a.directory != b.directory:
            state = "!"
        elif a.directory:
            state = "/"
        elif a.size != b.size:
            state = "!"
        else:
            state = "?"
        result[name] = state
    return result


def sync_plan(states):
    actions = {
        "L": "Local only: review for upload",
        "R": "Remote only: preserve",
        "!": "Different: review manually; replacement disabled",
        "?": "Unknown: verify hash first",
        "=": "Identical: no action",
        "X": "Excluded/protected: no action",
        "/": "Directory: not compared recursively",
    }
    return "\n".join(f"{state} {name}: {actions[state]}" for name, state in states.items())


def text_diff(local, remote):
    if b"\x00" in local or b"\x00" in remote:
        raise ValueError("Binary files cannot be displayed as text.")
    try:
        a = redact_secrets(local.decode("utf-8"))
        b = redact_secrets(remote.decode("utf-8"))
    except UnicodeDecodeError as exc:
        raise ValueError("Only UTF-8 text diffs are supported.") from exc
    lines = unified_diff(a.splitlines(), b.splitlines(), "local", "remote", lineterm="")
    return "\n".join(lines) or "No visible text differences (redaction may hide changes)."
