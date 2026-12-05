# Architecture

LazyMPY is a host-side Python application. It does not install an agent on a board.

| Module | Responsibility |
| --- | --- |
| app.py | Textual application, panels, bindings, worker coordination and cached state |
| backend.py | Serial discovery, serialized mpremote operations, transfer verification |
| filesystem.py | Entry model, path validation, bounded previews and heuristic redaction |
| comparison.py | Directory comparisons, exclusions, diffs and read-only plans |
| mutations.py / dialogs.py | Guarded single-entry mutations and confirmation UI |
| editor.py | UTF-8 editor, guarded local replacement |
| execution.py | Snapshot validation, direct mpremote serial transport, live output and interrupt |
| repl.py | Explicit consent for native REPL handoff |
| device.py | On-demand diagnostics and reset confirmation |
| shortcuts.py | Scrollable reference generated from registered bindings |

## Communication model

Discovery enumerates ports without opening them. Backend uses an RLock to serialize operations within the process. Most commands invoke mpremote with explicit connect and resume; the native REPL inherits terminal input/output. Script execution uses SerialTransport directly, enters raw REPL without a soft reset, sends a source snapshot and reads output until the protocol completion delimiters. The interrupt request sends Ctrl+C over the existing serial connection. The worker releases the transport on exit. This uses an internal mpremote API and needs compatibility testing when dependencies change.

Textual workers keep serial operations off the UI event loop; UI changes are dispatched back to the main thread. Busy flags and modal workflows prevent overlapping normal operations. These are process-local controls, not locks against other applications. No polling is performed. Device and execution operations invalidate cached remote state on return.

## Persistence and verification

Uploads stage a host snapshot and a remote temporary file, verify a readback hash, then publish by rename. Downloads compare two reads and use local hard-link publication. Local editor saves use a staged replacement and check for external changes. These checks assume exclusive maintenance access; they do not provide distributed atomicity or eliminate all races. Comparison hashes are host-side; no recursive comparison or automatic sync writes.

## Safety invariants

Never add implicit resets, robot motion, automatic probing, destructive retries, recursive deletion or silent overwrites. Confirm operations that change device state. Do not describe interruption as an emergency stop. Treat timeout and transport failure as an unknown outcome. Filename guards and redaction are limited safeguards, not authorization boundaries. Keep secrets out of logs, tests and public artifacts.

## Known limitations

No backup catalog, restore, rollback, encrypted archives, physical flash imaging, multi-device sessions or AI-agent execution interface yet. Remote editor is read-only. REPL is external. Execution result retains only the last 64 Ki characters in memory, not a durable log. Raw serial protocol and reset behavior vary by firmware. Hardware validation so far is limited to the MaxArm ESP32.
