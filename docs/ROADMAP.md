# Roadmap

This is a direction of development, not a promise of dates or completed functionality.

| Milestone | Scope |
| --- | --- |
| 0.1 | Discovery and explicit inspection |
| 0.2 | File manager, verified transfers, read-only comparisons |
| 0.3 | Interactive REPL, editor, execution and device management |
| 0.4 | Verified backup, recovery and rollback |
| 0.5 | Device profiles and preferences |
| 0.6 | AI-agent integration |
| 0.7 | Multiple-device management |
| 0.8 | Advanced firmware deployment |
| 0.9 | Documentation and distribution improvements |
| 1.0 | Public stable release after broader compatibility validation |

## Next milestone: 0.4

1. Recursive filesystem inventory and verified backup.
2. Backup catalog, manifest and integrity verification.
3. Selective restoration.
4. Transactional firmware replacement.
5. Recovery and rollback with explicit failure semantics.

Filesystem archives are not physical flash images. Board-specific full flash backup is a separate capability. Backups may contain credentials: use secure local storage, exclude artifacts from Git, and evaluate encryption before publishing backup functionality. Define recovery semantics and test interrupted writes before permitting overwrite. Never claim a rollback guarantee without testing it.
