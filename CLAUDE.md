# Claude Code instructions

@AGENTS.md

Use AGENTS.md as the canonical repository policy; do not duplicate or relax it. Read the README and architecture/roadmap/validation documents as relevant.

When working in Claude Code, inspect the repository and current Git state first, use the existing Conda or virtual environment, and keep changes in a focused feature branch. Prefer small increments with tests and a concise summary of actual checks. Ask the maintainer before executing commands against physical devices, modifying firmware, merging, tagging or publishing. Do not treat a passing mocked test as hardware acceptance.

The next planned development increment is verified filesystem backup (0.4.0-dev1), not raw flash imaging or automatic restore. Preserve the single-line footer and F1 shortcut reference.
