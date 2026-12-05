# Validation

## v0.3.0 milestone

Hardware acceptance reported by the maintainer using Hiwonder MaxArm ESP32, MicroPython v1.12, Windows and COM4. These are reported physical tests, not automated CI results.

| Increment | Result |
| --- | --- |
| v0.2.0 complete file manager | Previously accepted |
| v0.3.0-dev1 native REPL | 14/14 passed |
| v0.3.0-dev2 editor and shortcuts | 21/22 passed; shortcut scroll deferred |
| v0.3.0-dev3 execution regression | 12/12 passed after redesign |
| v0.3.0-dev4 device dashboard | 23/23 passed |

The dev3 regression specifically confirmed that F9 restores output and that Ctrl+C and F8 interrupt the script without closing LazyMPY. Device tests confirmed metrics, GC, diagnostic output, reset confirmation and communication recovery. The remaining shortcut scroll check needs a constrained terminal height.

The dev4 CI run [47555785827](https://github.com/ViniciusDeMartinViude/lazympy/actions/runs/47555785827) and initial release PR CI [47556288398](https://github.com/ViniciusDeMartinViude/lazympy/actions/runs/47556288398) completed successfully. CI runs Ruff and pytest on Windows, Linux and macOS with Python 3.11 and 3.12. The suite contains 67 expected test cases; consult current workflow logs for exact counts and outcomes.

## Release gate

Run Ruff and pytest in the development environment. Check the exact release commit's CI, confirm relevant hardware acceptance, record deferred checks and known limitations, then merge and tag. Never infer a hardware pass from mocked tests. Do not run reset or movement tests on connected actuators. Test with disposable scripts and files, exclusive serial access and a safe device state.

For new device reports, include board, firmware, host OS, Python, mpremote, Textual, tested commit, test identifiers and actual results. Sanitize logs and omit passwords, tokens and private files.
