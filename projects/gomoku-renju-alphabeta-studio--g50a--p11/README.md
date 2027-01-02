# Gomoku / Renju Alpha-Beta AI Interactive Studio

- **Batch**: `20270101-g50a` | **Slot**: `P11` | **Category**: `B` | **Track**: `standard` | **Stage**: `V3`

## Overview

Interactive 15x15 Gomoku HiDPI Canvas studio and Python engine featuring threat-scored alpha-beta search, immediate win/block detection, and move-history undo.

## Reference Projects & Gap Analysis

- [Piskvork / Gomocup](https://gomocup.org/): Windows tournament protocol; our studio provides a cross-platform HiDPI Canvas UI + clean Python alpha-beta engine.
- [Rapfi](https://github.com/dhbloo/rapfi): High-Elo C++ NNUE engine; our project focuses on transparent pattern-heuristic alpha-beta search and interactive playability.
- [Lishogi / PlayOK Gomoku](https://www.playok.com/en/gomoku/): Online multiplayer client; our studio works 100% offline with built-in AI opponent.

## Key Verification & Empirical Findings (V2 -> V3)

Verified 5-in-a-row detection, immediate tactical win/block search, strict `bool`/bounds input validation, and JS syntax (`node --check`).

## Independent Adversarial Review & V2 Remediation Summary

- R5 (Studios & Systems QA): Flagged `bool` coordinates accepted in `play()` (P1). Fixed in V2 with explicit `isinstance(..., bool)` rejection.

## Quick Start & Reproducibility

```bash
python3 -m unittest discover -s tests -v && node --check web/app.js
```

## Environment & Delivery Notes

- Repository status: `completed_local_pending_remote_push` (sandbox lacks GitHub remote credentials).
- Browser rendering note: `blocked_by_sandbox_chromium_zygote` (JS syntax verified via `node --check`; Python engine verified via `unittest`).
