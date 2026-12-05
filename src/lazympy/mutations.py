"""Guarded, single-entry filesystem operations."""
from pathlib import Path, PurePosixPath

from .filesystem import remote_join, safe_local_name

PROTECTED = frozenset({"boot.py", "main.py", "boot.mpy", "main.mpy", ".git"})


def validate_name(name):
    safe_local_name(name)
    if name.casefold() in PROTECTED:
        raise ValueError("Protected name: modification blocked.")
    return name


def local_mutation(operation, parent, name, value):
    parent = Path(parent)
    if operation == "mkdir":
        (parent / validate_name(value)).mkdir()
        return
    source = parent / validate_name(name)
    if source.is_symlink() or getattr(source, "is_junction", lambda: False)():
        raise ValueError("Links and junctions are not supported.")
    if operation == "delete":
        if source.is_dir():
            source.rmdir()
        else:
            source.unlink()
    elif operation == "rename":
        target = parent / validate_name(value)
        if target.exists() or target.is_symlink():
            raise ValueError("Destination exists.")
        if source.is_dir():
            raise ValueError("Directory rename disabled to protect nested firmware.")
        # Exclusive publication: never overwrite an existing local entry.
        target.hardlink_to(source)
        source.unlink()
    else:
        raise ValueError("Unknown operation.")


def remote_mutation_code(operation, parent, name, value):
    path = PurePosixPath(parent)
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError("Invalid remote directory.")
    if operation == "mkdir":
        target = remote_join(parent, validate_name(value))
        return f"import os; os.mkdir({target!r})"
    source = remote_join(parent, validate_name(name))
    if operation == "delete":
        return (
            "import os\n"
            f"if os.stat({source!r})[0] & 0x4000:\n"
            f" os.rmdir({source!r})\n"
            "else:\n"
            f" os.remove({source!r})"
        )
    if operation == "rename":
        target = remote_join(parent, validate_name(value))
        return (
            "import os\n"
            f"if {value!r} in os.listdir({parent!r}):\n"
            " raise OSError('Destination exists')\n"
            f"if os.stat({source!r})[0] & 0x4000:\n"
            " raise OSError('Directory rename disabled')\n"
            f"os.rename({source!r}, {target!r})"
        )
    raise ValueError("Unknown operation.")
