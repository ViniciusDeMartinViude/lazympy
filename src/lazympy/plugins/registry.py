"""Explicitly registered, trusted device extensions."""
from collections.abc import Callable
from dataclasses import dataclass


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
