# Checkers / English Draughts Minimax AI Studio

- **Batch**: `20270101-g50a` | **Slot**: `P12` | **Category**: `B` | **Track**: `standard` | **Stage**: `V3`

## Overview

Interactive 8x8 English Draughts HiDPI Canvas studio and Python engine with mandatory multi-jump captures, king promotion, 40-move draw clock, and alpha-beta AI.

## Reference Projects & Gap Analysis

- [Chinook Checkers](https://webdocs.cs.ualberta.ca/~chinook/): Solved checkers program; our studio delivers an accessible zero-dependency browser UI + verified Python engine.
- [Lidraughts](https://lidraughts.org/): Online draughts platform; our project runs 100% offline with clean mandatory-capture enforcement.
- [Cake Checkers Engine](https://www.fierz.ch/checkers.htm): C engine; our Python+JS implementation is self-contained and unit-tested for multi-jump & draw rules.

## Key Verification & Empirical Findings (V2 -> V3)

Verified mandatory capture chains, king crowning, 40-move no-capture/no-man-advance draw clock, `depth` validation, and JS syntax (`node --check`).

## Independent Adversarial Review & V2 Remediation Summary

- R5 (Studios & Systems QA): Flagged missing 40-move draw clock and `depth` validation (P1). Added `halfmove_clock` draw detection and strict `depth >= 1` validation in V2.

## Quick Start & Reproducibility

```bash
python3 -m unittest discover -s tests -v && node --check web/app.js
```

## Environment & Delivery Notes

- Repository status: `completed_local_pending_remote_push` (sandbox lacks GitHub remote credentials).
- Browser rendering note: `blocked_by_sandbox_chromium_zygote` (JS syntax verified via `node --check`; Python engine verified via `unittest`).
