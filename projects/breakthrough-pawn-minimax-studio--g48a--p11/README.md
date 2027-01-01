# Breakthrough Pawn-Race Alpha-Beta Minimax Studio

- **Batch / Slot**: `20270101-g48a` / `P11`
- **Category**: `B` | **Exploration**: `False` | **Real-Demand**: `False`
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Interactive HiDPI HTML5 Canvas & Python game engine for Dan Troyka's 6x6 Breakthrough board game, featuring alpha-beta minimax AI, legal forward/diagonal-capture move highlighting, and full promotion + elimination win detection.

## Key Verified V2 Highlights

- Playable 6x6 Breakthrough board with responsive HiDPI Canvas rendering, legal-move highlighting, and adjustable alpha-beta AI depth.
- R5 V2 hardening: guarded best_move(depth <= 0) against infinite recursion, added full elimination win check (when all opponent pawns are captured), and scaled Canvas click coordinates to CSS rect.

## Reference Projects & Gap Analysis

- **[Little Golem (Breakthrough)](https://www.littlegolem.net/)**: Turn-based correspondence server without an offline browser Canvas AI opponent or inspectable Python alpha-beta engine.
- **[BoardGameArena Breakthrough](https://boardgamearena.com/)**: Online multiplayer platform lacking zero-dependency local alpha-beta minimax introspection.
- **[Ludii General Game System](https://ludii.games/)**: JVM-based research framework rather than a lightweight instant-play HTML5 Canvas + Python studio.

## Verification & Honest Constraints

- Automated unit tests (`python3 -m unittest discover -s tests -v`) pass in V2/V3.
- Independent adversarial review: R5 (Studios & Systems Engines QA). See `docs/review_log.md`.
- Sandbox constraints: `completed_local_pending_remote_push (no GitHub PAT in sandbox)`; `blocked_by_sandbox_chromium_zygote (JS syntax verified via node --check; Matplotlib PNGs visually verified via view_file)`.
