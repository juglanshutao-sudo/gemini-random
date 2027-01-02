# Hex Connection Board Game (DSU + UCT-MCTS) Studio

- **Batch / Slot**: `20270101-g49a` / `P11`
- **Category**: `B` | **Exploration**: `False` | **Real Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)

## Overview
Interactive HiDPI Canvas Hex board game studio with Union-Find (DSU) virtual-edge win detection, swap-rule support, and UCT Monte Carlo Tree Search (MCTS) AI opponent backed by a verified pure-Python engine.

## Reference Projects & Gap Analysis
- [MoHex (Benzene Hex Engine)](https://github.com/cgao3/benzene-vanilla-cmake) — **Gap**: Heavy C++ competition engine requiring complex builds rather than a zero-dependency interactive browser studio + readable Python DSU/MCTS reference.
- [Little Golem Hex](https://www.littlegolem.net/) — **Gap**: Turn-based web server without local offline UCT-MCTS AI play or inspectable DSU virtual-node connectivity telemetry.
- [OpenSpiel Hex](https://github.com/google-deepmind/open_spiel) — **Gap**: RL research framework without a standalone zero-dependency HiDPI Canvas UI.

## V2 Verified Highlights & Remediation
- Virtual-node Union-Find (DSU) detects Top-Bottom (Player 1) and Left-Right (Player 2) winning chains in O(alpha(N)) per move, paired with UCT-MCTS AI.
- R5 V2 hardening: added strict post-win guards in `play()` and `best_move()` so moves cannot be played or queried after game termination.
- HiDPI Canvas Hex board (`web/index.html`, `web/app.js`) verified with `node --check`.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
node --check web/app.js
```

## Review & Verification
- **Adversarial Review**: R5 (Studios & Systems Engines QA) (see `docs/review_log.md`).
- **Sandbox Constraints**: `completed_local_pending_remote_push` (no GitHub PAT in sandbox); `blocked_by_sandbox_chromium_zygote` (JS syntax verified via `node --check`, Matplotlib PNGs visually verified via `view_file`).
