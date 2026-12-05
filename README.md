# LazyMPY

A keyboard-driven terminal interface for MicroPython, inspired by Lazydocker.

## Development preview

Python 3.11 or newer is required.

```sh
python -m pip install -e ".[dev]"
lazympy
```

The first increment discovers serial ports without opening them. Select a port and explicitly press **i** to inspect it, or **f** to list its root filesystem. **r** rescans ports; **q** quits.

**Safety:** mpremote operations can interrupt running MicroPython code even when using resume. Disconnect actuators or place robots in a safe maintenance state before inspection. No automatic board probing, resets, writes, or background polling. A timeout is not a guarantee of device recovery.

## Roadmap

- Device discovery and explicit read-only inspection (first increment)
- Remote file navigation, preview and local file transfers
- Exclusive interactive REPL handoff
- Verified backup and restore
- Device profiles and automation

## Development

```sh
python -m pytest
python -m ruff check .
```

Hardware acceptance testing is required before release. See the existing LICENSE.
