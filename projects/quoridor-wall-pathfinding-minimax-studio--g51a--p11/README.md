# Quoridor Wall-Pathfinding & 1-Ply Heuristic Studio (HiDPI Canvas + Python Engine)

> Batch `20270102-g51a` · Slot `P11` · Category `B` · Status `V3`

Interactive 9x9 Quoridor board game studio with BFS shortest-path wall-legality enforcement, pawn face-to-face jump rules, and a 1-ply shortest-path heuristic AI opponent.

## Key Findings & Verification
- **Outcome**: Verified BFS wall-legality rejection, pawn jump-over-opponent mechanics, and strict coordinate/wall-count validation.
- **Automated Verification**: `2/2 unittest + node --check`
- **Adversarial Review & V2 Remediation**: Audited by R5 QA. V2 rejected bool/float coordinates and negative walls_per_player, added empty-move guard, and clarified 1-ply heuristic docstring; 2/2 unit tests and node --check pass.

## Reference Projects & Gap Analysis
- **[Board Game Arena Quoridor](https://boardgamearena.com/gamepanel?game=quoridor)**: BGA requires online accounts; our studio runs locally offline with real-time BFS path visualization and an inspectable Python rules engine.
- **[Quoridor-AI (Minimax + A*)](https://github.com/topics/quoridor)**: Many open-source clones skip diagonal jump-around-wall rules or wall-overlap checks; our engine enforces full BFS legality and jump rules.
- **[Gigamic Official Quoridor Rules](https://en.gigamic.com/game/quoridor)**: Official rules are print-only; our studio embeds interactive wall-blocking feedback and path distance HUD directly on Canvas.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
