"""Explicitly registered, trusted device extensions."""
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class PluginAction:
    key: str
    title: str
    command: str
    warning: str = ""


@dataclass(frozen=True)
class DevicePlugin:
    identifier: str
    title: str
    description: str
    actions: tuple[PluginAction, ...]
    render: Callable[[str], str]


def registered_plugins():
    from .maxarm import MAXARM

    return (MAXARM,)
