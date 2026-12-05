# Contributing

Thank you for helping improve LazyMPY. Use GitHub issues for reproducible bugs and compatibility reports; describe the expected behavior, actual behavior, device and host versions, and sanitized output.

## Development workflow

```sh
python -m pip install -e ".[dev]"
python -m pre_commit install
python -m ruff check .
python -m pytest -v
```

Create a focused branch from main, keep changes small, add regression tests, update relevant documentation and open a pull request. Use English identifiers, comments, documentation and commit messages. Keep CI green on all supported host environments. Use mock transports for automated tests; never require a real board in CI. Hardware acceptance is separate. See [AGENTS.md](AGENTS.md) and [validation](docs/VALIDATION.md).

Never commit firmware dumps, credentials, backup archives, device-specific private configuration or unsanitized logs. Preserve the MIT license. Do not perform physical device tests without explicit permission and safe maintenance conditions. No auto reset or motion; do not weaken existing overwrite guards. If a change requires a new dependency or destructive behavior, explain why and request review.
