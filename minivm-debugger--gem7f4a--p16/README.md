# MiniVM Time-Travel Debugger (`P16`)

- **Project ID**: `minivm-debugger--gem7f4a--p16`
- **Batch**: `20261230-gem-7f4a` | **Category**: `G` (基础系统与底层实验) | **Stage**: `V3` (`已完成`)
- **Entry Point**: `minivm.py`

## Overview
From-scratch MiniLang compiler (lexer, recursive-descent AST, stack bytecode) and reversible time-travel VM with tick-level forward/backward stepping, locals diff inspector, CLI trace exporter, and interactive browser debugger.

## References (>= 3)
- **Crafting Interpreters (Robert Nystrom)** (https://craftinginterpreters.com/): Added deterministic tick-snapshot time-travel stepping & variable diffing
- **rr (Mozilla Record & Replay Debugger)** (https://rr-project.org/): Self-contained educational VM & live browser timeline scrubber
- **Python Tutor (Philip Guo)** (https://pythontutor.com/): Added bytecode disassembly synchronized with source lines and variable change highlights

## V0–V3 Iteration & Independent Review Record
- **V0 → V1**: Built full runnable implementation with automated tests/benchmarks and verified syntax/execution.
- **V2 Independent Review & Fixes**: Restored JS/Python parity: added unary negation (parseUnary/NEG), guarded division & modulo by zero, guarded top-level RET against <main> frame underflow in both Python and JS.
- **V3 Verification**: Re-verified all automated tests, scripts, and repository compliance (`validate_repo.py` 0 errors).

## Environment Limitations (Honest Record)
- Headless Chromium visual screenshots are blocked in the non-root sandbox container (`dbus/zygote`), so HTML/JS apps were verified via `node --check`, static audit, and Python parity tests; scientific charts were rendered with `matplotlib` and visually inspected.
