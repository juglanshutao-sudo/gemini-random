# Awale / Oware Mancala Studio with Alpha-Beta Minimax AI & Grand-Slam Rule Engine

**Batch**: `20270102-g52b` | **Slot**: `P12` | **Category**: `B` | **Status**: `V3`

## Overview
Interactive West African Awale/Oware Mancala studio enforcing authentic 12-pit sowing (skipping origin pit on >=12 seeds), 2-or-3-seed backward capture, anti-starvation feeding rule, grand-slam protection, and depth-configurable Alpha-Beta Minimax AI.

## Key Result
Enforces authentic Oware rules including grand-slam and mandatory opponent feeding, backed by an Alpha-Beta Minimax AI and strict state/depth validation.

## Reference Projects & Gap Analysis
- [Romein & Bal (2002) — Solving the Game of Awari](https://www.cs.vu.nl/~bal/awari.html) — *Gap*: Retrograde endgame database on supercomputers; our studio implements authentic interactive Oware play with lightweight Alpha-Beta search.
- [Board Game Arena — Oware](https://boardgamearena.com/gamepanel?game=oware) — *Gap*: Online multiplayer platform; our offline HiDPI studio includes inspectable grand-slam/feeding rules and local Minimax AI.
- [Wikipedia — Oware Official Rules](https://en.wikipedia.org/wiki/Oware) — *Gap*: Prose rule specification; our project translates every edge case (12+ seed skip, grand slam, starvation) into tested Python + JS engines.

## Verification & Adversarial Review Summary
- **Verification**: unittest (-W error::ResourceWarning) PASS + node --check PASS
- **Review Summary**: Audited by R5 Studios & Systems QA. V2 fixed best_move(depth<=0) RecursionError crash and added strict validation for scores, turn, and bool inputs; unittest and node --check pass. Live Chromium screenshot blocked by sandbox zygote.
- **Detailed Log**: See [`docs/review_log.md`](docs/review_log.md)
