"""Adapter for the MaxArm v0.8.3 maintenance protocol.

This adapter does not include or install robot firmware.
"""
import json

from .registry import DevicePlugin, PluginAction

# Do not import main or MaxArmApp: those imports can initialize hardware.
# Inspect the existing boot namespace rather than executing startup files.
PREAMBLE = """import ujson
import Maintenance
if not callable(globals().get('enter_maintenance')) or not callable(globals().get('exit_maintenance')):
 raise RuntimeError('MaxArm maintenance boot helpers unavailable')
if type(globals().get('MAINTENANCE_ACTIVE')) is not bool:
 raise RuntimeError('MaxArm active boot mode unavailable')
"""
STATUS = """print('LAZYMPY_PLUGIN:' + ujson.dumps({
 'active': MAINTENANCE_ACTIVE,
 'requested': Maintenance.requested()
}))
"""


def command(change=""):
    return PREAMBLE + change + STATUS


def render_status(output):
    for line in reversed(output.splitlines()):
        if line.startswith("LAZYMPY_PLUGIN:"):
            data = json.loads(line.removeprefix("LAZYMPY_PLUGIN:"))
            active, requested = data.get("active"), data.get("requested")
            if type(active) is not bool or type(requested) is not bool:
                raise ValueError("Invalid maintenance status response.")
            return (
                f"Active at last boot: {'MAINTENANCE' if active else 'NORMAL'}\n"
                f"Requested next boot: {'MAINTENANCE' if requested else 'NORMAL'}\n"
                f"{'REBOOT REQUIRED' if active != requested else 'Request matches boot state'}\n"
                "Boot state is not proof of actuator isolation or stopped motion."
            )
    raise ValueError("MaxArm maintenance status unavailable; inspect firmware.")


MAXARM = DevicePlugin(
    identifier="maxarm-maintenance",
    title="MaxArm Maintenance",
    description="MaxArm v0.8.3-compatible firmware only. No automatic probe or reboot.",
    actions=(
        PluginAction("r", "Read maintenance status", command()),
        PluginAction(
            "e", "Request maintenance", command("enter_maintenance()\n"),
            "Stop external clients and ensure motion is complete. This only requests "
            "maintenance at the next reboot; it does not stop the robot.",
        ),
        PluginAction(
            "d", "Clear maintenance request", command("exit_maintenance()\n"),
            "Only clear after verified deployment. Normal startup may automatically "
            "HOME the robot. This action does not reboot.",
        ),
    ),
    render=render_status,
)
