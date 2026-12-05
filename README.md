# LazyMPY

A keyboard-driven terminal interface for MicroPython, inspired by Lazydocker.

## Development preview

Python 3.11 or newer is required.

```sh
python -m pip install -e ".[dev]"
lazympy
```

Serial discovery does not open ports. Select a port and press **i** for information or **f** to open its root directory. **Tab** switches focus, arrows select entries, **Enter** opens directories or previews files, **v** previews, **l** refreshes the local pane, **r** rescans ports, and **q** quits. Remote navigation and bounded UTF-8 previews are available. Keys 1–5 focus devices, local, remote, preview and logs. **u** uploads the highlighted local file into the open remote directory; **d** downloads the highlighted remote file into the open local directory. Both refuse existing destinations. Uploads are staged and verified by readback SHA-256; downloads are read twice and compared before publication. Failed uploads may leave a staging file; inspect it manually. Download publication requires local filesystem hard-link support. Common configuration secrets are masked heuristically in previews, not guaranteed to catch every secret.

**Safety:** mpremote operations can interrupt running MicroPython code even when using resume. Disconnect actuators or place robots in a safe maintenance state before inspection. No automatic board probing, resets, writes, or background polling. Transfers are explicit and must be performed only while hardware and other filesystem writers are inactive. A timeout is not a guarantee of device recovery.

## File management

F5 refreshes the focused filesystem. F7 creates a directory, F2 renames a file, and Delete removes a file or empty directory after explicit confirmation. Existing destinations, parent entries, boot/main Python files and .git names are protected for these operations. Directory rename and recursive deletion are disabled. Local file rename requires hard-link support. Remote mutations require exclusive maintenance access. Overwriting remains disabled.

## Comparison and planning

Open both directories and press c to compare their currently loaded listings (F5 refreshes each pane). ? means equal size but unverified, ! means different size/type or hash, = means SHA-256 match at verification time, L/R means local/remote only, X excluded, / directory. Select a matching file and press h to verify full hashes or x for a UTF-8 diff (64 KiB per file). s shows a read-only plan in the preview panel; no synchronization writes are performed. Comparisons are non-recursive and exact-name based. Default exclusions cover protected names and common config/credential filenames; patterns are defined in comparison.py, not yet editable in the UI. Secret masking is heuristic. Work with inactive filesystem writers; refresh after external changes. Remote hash checks use a temporary host copy, not device-side hashing.

## Interactive REPL

Select a serial device and press F4. Confirm the maintenance-state warning to temporarily suspend the file manager and launch the native mpremote REPL with inherited terminal input/output. Use Ctrl+C to interrupt device code and Ctrl-] to exit mpremote and return to LazyMPY. Command editing and history depend on the device REPL. No automatic reset is requested by LazyMPY. File operations are unavailable during the handoff. On return, the remote listing and comparison state are invalidated; press f to reload. REPL commands are unrestricted and can bypass file protections. An embedded console is not yet implemented.

## Editor and shortcuts

F1 opens the complete scrollable shortcut reference; the main footer shows essential function keys on a single line. Select a file and press F3 to open the editor. Python syntax highlighting, line numbers, undo/redo and Ctrl+F search are supported. Ctrl+S saves local files via staged replacement after checking for external changes; Esc closes with explicit discard confirmation if modified. Protected local files are read-only. Remote files are read-only and sensitive filenames are excluded; use the existing download action for a local copy. The editor accepts UTF-8 text up to 256 KiB, preserves uniform CRLF or LF on save, and normalizes mixed line endings. Work without concurrent file writers. No remote writes are performed by the editor.

## Script execution

Select a serial device and focus a local Python file, then press F6. Confirm the filename, port and SHA256 of the captured source. LazyMPY keeps its interface active and uses the mpremote serial transport without a soft reset. Output streams into the preview panel; F8 or Ctrl+C sends a device interrupt. There is no automatic upload or reset, but arbitrary script code may change the device or operate actuators. Use safe maintenance conditions. A host interruption does not prove the device stopped. On return, cached remote listings are invalidated and F9 displays the last exit status and elapsed time. The last 64 Ki characters of output are retained in memory. The serial transport API is not stable across all mpremote versions. Protected startup filenames are blocked. F1 lists all shortcuts.

## Device management

F10 opens a dedicated dashboard for the selected port. R requests metrics; G runs garbage collection; M and S request memory and root filesystem diagnostics. B and H request soft and hard reset respectively, with explicit confirmation. Disconnect actuators before reset; startup behavior depends on firmware and mpremote. Reset outcome is not guaranteed by host exit status. No automatic polling, retry or reconnect; R explicitly checks communication again after confirming safe hardware state. Unsupported optional metrics are unavailable. RAM represents the MicroPython heap, storage represents the root filesystem, not physical flash. Closing the dashboard invalidates remote listings.\n\n## Roadmap

- Device discovery and explicit read-only inspection (first increment)
- Remote file navigation, preview and local file transfers
- Exclusive interactive REPL handoff
- Verified backup and restore
- Device profiles and automation

## Development

Install the optional developer dependencies and enable the local Ruff hook with `python -m pre_commit install`. Activate the development environment before committing. CI also runs Ruff and pytest.

```sh
python -m pytest
python -m ruff check .
```

Hardware acceptance testing is required before release. See the existing LICENSE.
