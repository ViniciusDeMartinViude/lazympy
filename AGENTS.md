# Agent instructions for LazyMPY

These instructions apply repository-wide to human-supervised coding agents, including Codex and Claude Code.

## Mission and current checkpoint

Build a portable, keyboard-driven MicroPython terminal workspace using Textual, mpremote and pyserial. Preserve the validated 0.3.0 functionality. Next planned milestone: 0.4 backup, recovery and rollback. Read README.md, docs/ARCHITECTURE.md, docs/ROADMAP.md and docs/VALIDATION.md before changing relevant functionality. Inspect the current branch and commit; do not assume a previous chat or this checkpoint reflects the actual working tree.

## Development procedure

- Inspect git status and relevant source/tests before editing. Preserve unrelated user changes; never force-push, discard changes or rewrite history without explicit permission.
- Use a focused feature branch and small reviewable increments. English code, commit messages and documentation.
- Add focused regression tests, including failure paths and cancellation. Mock serial transport for automated tests.
- Run `python -m ruff check .` and `python -m pytest -v` in the activated development environment. Install with `python -m pip install -e ".[dev]"`; optionally enable `python -m pre_commit install`.
- Report exact commands, observed results, commit IDs, changed files and unverified behavior. Never claim a test passed without evidence.
- Update user guide, architecture, changelog and validation record when behavior changes. Do not bump stable versions, merge, tag, publish or deploy without maintainer authorization.

## Non-negotiable safety constraints

- No automatic serial probing, polling, reset, actuator motion, background writes or destructive retries.
- Use explicit selected ports, exclusive serial access through the backend and clear busy-state cleanup. Never open a second connection to interrupt a running script.
- Keep operations responsive using Textual workers; marshal UI updates to the UI thread.
- Preserve confirmation, cancellation, no-overwrite transfer semantics, protected startup filename guards and cache invalidation. Do not add recursive deletion or direct remote editing before approved recovery mechanisms.
- Never treat a serial timeout as success; state may be unknown. A software interrupt is not an emergency stop.
- Hardware acceptance requires maintainer participation, safe maintenance conditions and disconnected actuators for resets. Do not run live hardware commands merely to test code.
- Never expose credentials, device dumps, backups, secrets or private configuration in commits, logs, test fixtures or public issues.
- Backup development must distinguish filesystem archives from raw flash, verify manifests and staged data, and fail closed on unsafe paths or incomplete backups. Do not promise automatic rollback until its failure cases are validated.

## UI conventions

Keep the main shortcut footer to one line. Register new bindings centrally so F1 remains authoritative; add contextual shortcuts for modal screens. Use clear status/error output, cancel-first destructive dialogs and existing focus conventions. Do not use a second footer row to solve shortcut crowding.

## Compatibility

Python >=3.11; CI matrix Windows/Linux/macOS on 3.11 and 3.12. Physical baseline: MaxArm ESP32 with MicroPython v1.12. Use feature detection for optional firmware APIs. Internal mpremote transport compatibility must be tested; avoid assuming a modern firmware API exists. Do not claim hardware compatibility beyond observed tests.
