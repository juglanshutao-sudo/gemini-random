# Reversi / Othello Alpha-Beta Minimax Studio

- **Batch / Slot**: `20270101-g49a` / `P12`
- **Category**: `B` | **Exploration**: `False` | **Real Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)

## Overview
Interactive HiDPI Canvas 8x8 Reversi / Othello studio with legal-move highlighting, forced-pass handling, mobility & corner-weighted Alpha-Beta Minimax AI, and exact terminal disc-difference scoring.

## Reference Projects & Gap Analysis
- [Edax Reversi Engine](https://github.com/abulmo/edax-reversi) — **Gap**: High-performance C bitboard solver without a zero-dependency interactive HiDPI web studio and readable Python Alpha-Beta engine.
- [eOthello](https://www.eothello.com/) — **Gap**: Online multiplayer platform rather than an offline inspectable studio with adjustable Alpha-Beta search depth and live evaluation telemetry.
- [AlphaZero General Othello](https://github.com/suragnair/alpha-zero-general) — **Gap**: Requires PyTorch training pipelines instead of instant zero-dependency interactive play.

## V2 Verified Highlights & Remediation
- Complete 8x8 Reversi ruleset with 8-direction flip resolution, automatic forced-pass transitions, and Alpha-Beta Minimax with positional + mobility evaluation.
- R5 V2 hardening: fixed critical `turn == 0` sentinel collision with empty cell `0` (strictly using `1`/`-1` players and `game_over` state) and switched terminal `evaluate()` to exact disc-count difference scaled above heuristic bounds.
- HiDPI Canvas board (`web/index.html`, `web/app.js`) verified with `node --check`.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
node --check web/app.js
```

## Review & Verification
- **Adversarial Review**: R5 (Studios & Systems Engines QA) (see `docs/review_log.md`).
- **Sandbox Constraints**: `completed_local_pending_remote_push` (no GitHub PAT in sandbox); `blocked_by_sandbox_chromium_zygote` (JS syntax verified via `node --check`, Matplotlib PNGs visually verified via `view_file`).
