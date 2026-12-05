# User guide

## Getting started

Install as described in the README. On Windows an example development environment is:

```powershell
conda create -n lazympy python=3.11
conda activate lazympy
python -m pip install -e ".[dev]"
lazympy
```

On Linux/macOS use a virtual environment or Conda. Ensure the serial driver and account permissions are correct; close other serial monitors. Start from the directory you want in the local pane.

## Main screen

| Key | Action |
| --- | --- |
| Tab / arrows / Enter | Focus, navigate, open directory or preview file |
| 1 / 2 / 3 / 4 / 5 | Devices / local / remote / preview / log |
| F1 | Scrollable shortcut reference; Escape closes |
| r / i / f | Rescan ports / inspect device / open remote root |
| l / v | Refresh local / preview focused file |
| F2 / F7 / Delete | Rename file / create directory / delete entry |
| F3 | Open editor for focused file |
| F4 | Native REPL for selected port |
| F5 | Refresh focused filesystem |
| u / d | Upload selected local file / download selected remote file |
| c / h / x / s | Compare listings / hash selected matching file / diff / read-only plan |
| F6 / F8 / F9 | Run local script / interrupt / last execution result |
| F10 | Device dashboard |
| q | Quit when idle |

The footer is intentionally one line; narrow terminals may clip it. F1 is the authoritative shortcut reference. Key behavior depends on focus and current operation.

## File management

Open the remote directory using f. Navigate with Enter. Upload and download target the currently open opposite directory; existing destinations are refused. Uploads use a temporary remote name and readback SHA-256, then rename. Downloads read twice, compare hashes and publish with a local hard link. Failed uploads may leave a staging file. Local downloads and renames require hard-link support. Do not use concurrent writers.

Rename is file-only. Delete is for a file or empty directory; there is no recursive deletion. Confirmation is required for mutations. Startup names boot.py, main.py, boot.mpy, main.mpy and .git are protected by mutation guards. These guards are not comprehensive; uploads and arbitrary code have different rules. Preview is limited to 8 KiB, and common secrets are masked heuristically.

### Directory comparison

| Marker | Meaning |
| --- | --- |
| = | Hash matched at verification time |
| ! | Different size/type or hash |
| ? | Same size, hash unverified |
| L / R | Local only / remote only |
| X | Excluded |
| / | Directory, not recursively compared |

Comparisons use cached exact-name listings, not recursive traversal. Refresh both panes after changes. Hash verification downloads a host temporary copy. Text diffs are limited to 64 KiB per file. Default exclusions include protected names and common credential/config filenames. The plan never applies changes.

## Editor

F3 opens the focused file. Local regular UTF-8 files up to 256 KiB can be edited; protected local filenames are read-only. Remote files are read-only and sensitive/protected remote names are excluded. Download using d to edit a local copy.

Ctrl+S saves via staged local replacement with an external-content change check; Ctrl+F opens literal text search, Enter finds the next match; Ctrl+Z and Ctrl+Y use native undo/redo. Escape closes search first, then the editor; unsaved changes require explicit discard. Uniform CRLF is preserved, mixed line endings normalize to LF. Python highlighting is supported. Do not edit concurrently with another writer.

## REPL and script execution

F4 launches native mpremote REPL after confirmation and suspends the TUI temporarily. Ctrl+C interrupts device code, Ctrl+] returns to LazyMPY. History depends on the device REPL.

F6 runs a selected local .py file on the selected port after displaying its snapshot SHA-256. Protected startup filenames are blocked. Live output appears in the preview panel. F8 or Ctrl+C requests an interrupt over serial, not a host process kill. F9 restores the last summary and up to 65,536 characters of output. The script is not permanently uploaded, but its instructions may write to the device. An interrupt timeout reports unconfirmed device state; inspect it safely before continuing. No automatic reset is requested. Refresh remote listings after execution.

## Device dashboard

F10 opens the dashboard; no polling or initial probe. Press r for metrics, g for garbage collection (before/after free memory), m for detailed memory, s for raw filesystem diagnostics, b for soft reset, h for hard reset, Escape to close when idle. Reset requires confirmation, with Cancel initially focused. Physically disconnect actuators before resetting; startup may move hardware. After reset, metrics are invalidated; check safe device state and explicitly refresh. A returned reset command is not proof of a completed reboot.

Heap statistics refer to the MicroPython heap, root filesystem capacity is not physical flash capacity, and unsupported optional metrics show unavailable.

## Troubleshooting

- Port unavailable: close other serial applications, check cable, driver and permissions, then rescan.
- Timeout or unknown device state: do not retry writes automatically; inspect the hardware and refresh manually once safe.
- Shortcut missing: open F1; verify terminal function-key forwarding and focus.
- Binary or large file: download for inspection using another tool.
- Unexpected output or API incompatibility: report OS, Python, mpremote, Textual and device firmware versions, with sanitized logs. Never publish credentials or private firmware.
