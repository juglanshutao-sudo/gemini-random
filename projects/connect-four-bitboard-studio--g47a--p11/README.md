# Connect Four 64-Bit Bitboard & Alpha-Beta Negamax Studio

- **Batch / Slot**: `20270101-g47a` / `P11`
- **Category**: `B` | **Exploration R&D**: `False` | **Real-Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)
- **Independent Adversarial Review**: R5 (c_8683272480e71a09 Studios & Engines QA)

## Overview
Interactive HiDPI Canvas Connect Four studio backed by a 64-bit bitboard representation (`7x6` board with sentinel top row), `O(1)` 4-direction bitwise win detection, center-column move ordering, and alpha-beta negamax AI with exact Python/JS engine parity.

## Verified V2/V3 Highlights
- 64-bit bitboard `is_win()` uses 4 shift-and-mask operations (`1, 7, 6, 8`); center-first move ordering `[3,2,4,1,5,0,6]` with alpha-beta pruning (`2/2` unit tests PASS).
- R5 V2 hardening: terminal-win guard prevents playing after victory, generation token cancels stale `setTimeout` AI moves on Reset, Python/JS evaluation parity verified, and `.stats` line breaks fixed.

## Reference Projects & Gap Analysis
- **[Pascal Pons Connect 4 Solver](https://connect4.gamesolver.org/)** — Gap: C++ strong solver web demo; lacks paired Python bitboard engine and transparent interactive evaluation/bitboard inspection.
- **[John Tromp Fhourstones](https://tromp.github.io/c4/fhour.html)** — Gap: CLI C benchmark solver without an interactive visual HiDPI browser studio.
- **[Lichess / BoardGameArena Connect Four](https://boardgamearena.com/)** — Gap: Multiplayer game portals without open bitboard inspection or educational alpha-beta depth controls.

## Verification
```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
See `docs/review_log.md` for full independent adversarial review findings and V2 remediations.
