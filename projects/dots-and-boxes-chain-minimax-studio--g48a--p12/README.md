# Dots and Boxes Chain-Tactics Alpha-Beta Studio

- **Batch / Slot**: `20270101-g48a` / `P12`
- **Category**: `B` | **Exploration**: `False` | **Real-Demand**: `False`
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Interactive HiDPI HTML5 Canvas & Python game engine for Dots and Boxes with extra-turn chain scoring, alpha-beta minimax AI, bounds-checked edge application, and full win/loss/draw end-of-game detection.

## Key Verified V2 Highlights

- Interactive Dots and Boxes studio with hover edge preview, chain-turn preservation, and alpha-beta minimax AI.
- R5 V2 hardening: strict edge bounds validation preventing negative-index wraparound, depth >= 1 guard in best_move, scaled Canvas pointer coordinates, and explicit Draw! UI banner.

## Reference Projects & Gap Analysis

- **[Berlekamp's The Dots and Boxes Game](https://en.wikipedia.org/wiki/Dots_and_boxes)**: Mathematical theory text without an interactive zero-dependency Canvas studio and unit-tested Python alpha-beta engine.
- **[Papergames.io Dots and Boxes](https://papergames.io/)**: Ad-supported web game without open inspectable minimax engine or reproducible chain-scoring unit tests.
- **[OpenSpiel (Dots and Boxes)](https://github.com/google-deepmind/open_spiel)**: Large C++/Python RL framework rather than an instant standalone browser Canvas studio.

## Verification & Honest Constraints

- Automated unit tests (`python3 -m unittest discover -s tests -v`) pass in V2/V3.
- Independent adversarial review: R5 (Studios & Systems Engines QA). See `docs/review_log.md`.
- Sandbox constraints: `completed_local_pending_remote_push (no GitHub PAT in sandbox)`; `blocked_by_sandbox_chromium_zygote (JS syntax verified via node --check; Matplotlib PNGs visually verified via view_file)`.
