"""Filesystem models shared by local and remote browsers."""
import json
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


@dataclass(frozen=True)
class Entry:
    name: str
    directory: bool
    size: int = 0


def ordered(entries):
    return sorted(entries, key=lambda e: (not e.directory, e.name.casefold()))


def local_entries(path):
    entries = []
    for child in Path(path).iterdir():
        info = child.stat()
        entries.append(Entry(child.name, child.is_dir(), info.st_size))
    return ordered(entries)


def remote_entries(output):
    # Ignore transport chatter outside the explicitly marked payload.
    for line in reversed(output.splitlines()):
        if line.startswith("LAZYMPY:"):
            rows = json.loads(line.removeprefix("LAZYMPY:"))
            return ordered([Entry(str(n), bool(mode & 0x4000), size)
                            for n, mode, size in rows])
    raise ValueError("Remote directory response missing.")


def remote_join(parent, name):
    if name == "..":
        return str(PurePosixPath(parent).parent)
    if not name or "/" in name or name == ".":
        raise ValueError("Invalid remote filename.")
    return str(PurePosixPath(parent) / name)


PREVIEW_LIMIT = 8192


def preview_text(data):
    if b"\x00" in data:
        return "[Binary file: preview unavailable]"
    try:
        return redact_secrets(data[:PREVIEW_LIMIT].decode("utf-8"))
    except UnicodeDecodeError:
        return "[Binary or non-UTF-8 file: preview unavailable]"


def safe_local_name(name):
    if (not name or name in (".", "..") or any(c in name for c in '/\\:*?"<>|')
            or name.endswith((" ", ".")) or any(ord(c) < 32 for c in name)):
        raise ValueError("Unsafe local filename.")
    stem = name.split(".")[0].upper()
    if stem in {"CON", "PRN", "AUX", "NUL"} or re.fullmatch(r"(COM|LPT)[1-9]", stem):
        raise ValueError("Reserved local filename.")
    return name


def redact_secrets(text):
    # Conservative whole-line masking for common configuration assignments.
    pattern = r"(?im)^(\s*[\"']?[\w.-]*(?:password|passwd|secret|token|api[_-]?key)[\w.-]*[\"']?\s*[:=]).*$"
    return re.sub(pattern, r"\1 [REDACTED]", text)
