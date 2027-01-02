# Mancala (Kalah 6x4) Alpha-Beta Minimax Studio

- **Batch / Slot**: `20270101-g47a` / `P12`
- **Category**: `B` | **Exploration R&D**: `False` | **Real-Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)
- **Independent Adversarial Review**: R5 (c_8683272480e71a09 Studios & Engines QA)

## Overview
Interactive HiDPI Canvas Kalah (6-pit, 4-seed) Mancala studio with exact extra-turn and opposite-pit capture rules, terminal stone-sweep scoring, and alpha-beta minimax AI with paired Python/JS engines.

## Verified V2/V3 Highlights
- Full Kalah rule fidelity: extra turns on landing in own store, opposite-pit captures on empty own pit, and end-game sweep (`2/2` unit tests PASS).
- R5 V2 hardening: input validation on pit counts/seeds, `gameGen` token eliminating `setTimeout` reset races, synchronized terminal `* 100` scoring parity between Python and JS, and `.stats` CSS fix.

## Reference Projects & Gap Analysis
- **[Irving, Donkers & Uiterwijk (2000) Solving Kalah](https://project.dke.maastrichtuniversity.nl/games/files/phd/Irving_thesis.pdf)** — Gap: Academic solver study without a playable HiDPI browser UI or lightweight Python reference engine.
- **[BoardGameArena Kalah](https://boardgamearena.com/)** — Gap: Closed multiplayer platform without inspectable minimax search depth or heuristic telemetry.
- **[Coolmath Games Mancala](https://www.coolmathgames.com/0-mancala)** — Gap: Casual web game without deterministic alpha-beta engine or automated unit-testable rule verification.

## Verification
```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
See `docs/review_log.md` for full independent adversarial review findings and V2 remediations.
