# LazyMPY

![LazyMPY — MicroPython development. Without leaving your terminal.](docs/assets/lazympy-banner.svg)

[![CI](https://github.com/ViniciusDeMartinViude/lazympy/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/ViniciusDeMartinViude/lazympy/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
![License MIT](https://img.shields.io/badge/license-MIT-green)

**A keyboard-driven terminal workspace for MicroPython development, inspired by Lazydocker.**

Manage files, edit code, run scripts, inspect connected boards and access the MicroPython REPL without leaving your terminal. Built with Textual, mpremote and pyserial.

## What you can do

- Browse local and device files side by side; preview text, upload and download with SHA-256 readback verification.
- Compare directories, check file hashes, inspect text diffs and generate read-only synchronization plans.
- Edit local Python files with syntax highlighting, line numbers, search and undo/redo.
- Execute local MicroPython scripts directly on a device, with live output and a serial interrupt action.
- Open the native interactive REPL.
- Inspect heap, filesystem and optional hardware metrics, run garbage collection and explicitly request resets.

## Quick start

Requires Python 3.11 or later, Git and a compatible serial-connected MicroPython device. CI covers Windows, Linux and macOS with Python 3.11 and 3.12; physical acceptance has been performed on the Hiwonder MaxArm ESP32 running MicroPython v1.12. Other boards and terminals are not yet hardware-certified.

```sh
git clone https://github.com/ViniciusDeMartinViude/lazympy.git
cd lazympy
python -m pip install .
lazympy
```

Launch from your project directory to browse its files. No board is automatically opened or probed at startup. Select a serial port, then press **f** to browse its root or **F10**, followed by **r**, for device metrics.

| Key | Action |
| --- | --- |
| F1 | All shortcuts |
| F3 | Editor |
| F4 | Native REPL |
| F6 | Run selected local script |
| F8 / Ctrl+C | Request interruption during script execution |
| F9 | Last execution summary and output |
| F10 | Device dashboard |

See the [user guide](docs/USER_GUIDE.md) for every shortcut and operation.

## Safety and scope

**Serial inspection can interrupt running firmware. Disconnect actuators before testing or resetting robots and use a safe maintenance state.** No automatic reset, write, connection or background polling is requested by LazyMPY. Scripts and REPL commands are unrestricted; they can change files, reset boards or move hardware. Interrupt requests are not emergency stops. Do not rely on this software as a safety controller.

Transfers refuse existing destinations; editor changes are local only. There is no verified backup/restore or transactional firmware replacement yet. Do not treat the filename guards as a security boundary. Work with exclusive access and no concurrent writers.

## Project status

Version 0.3.0: interactive development milestone. The dev4 build passed CI and 23/23 device dashboard acceptance checks; earlier REPL, editor and execution increments were also accepted. Shortcut scrolling under constrained terminal height remains deferred. See [validation](docs/VALIDATION.md) and [changelog](CHANGELOG.md).

The next milestone is verified filesystem backup and recovery. See [roadmap](docs/ROADMAP.md).

## Contributing

Bug reports, device compatibility reports, documentation improvements and contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md), [architecture](docs/ARCHITECTURE.md) and [AGENTS.md](AGENTS.md).

[MIT license](LICENSE). Independent open-source project; not affiliated with MicroPython, Hiwonder or Lazydocker.

## Development preview: device plugins

See [plugin guide](docs/PLUGINS.md) for the initial trusted extension registry and MaxArm maintenance adapter.
