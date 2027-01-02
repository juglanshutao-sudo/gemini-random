# Review Log — P12 Reversi / Othello Alpha-Beta Minimax Studio

## Independent Adversarial Review (R5 — Studios & Systems Engines QA)
- [P0] When the game ended, `turn` was set to `0`, colliding with the empty-cell sentinel `0` in board queries.
- [P0] Terminal `evaluate()` returned positional heuristic weights instead of exact disc-count difference, causing the AI to mis-rank endgame wins/losses.

## V2 Remediation & Verification
- Kept `turn` strictly in `{1, -1}` and tracked completion via explicit `game_over` / `winner()` state.
- Updated `evaluate()` to return exact `10000 * (black - white)` (oriented by player) on terminal states so endgame search always optimizes true win/loss/draw outcome.
- Added terminal-state and endgame-ranking regression tests; verified `unittest` and `node --check web/app.js`.
