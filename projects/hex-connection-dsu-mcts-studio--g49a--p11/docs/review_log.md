# Review Log — P11 Hex Connection Board Game (DSU + UCT-MCTS) Studio

## Independent Adversarial Review (R5 — Studios & Systems Engines QA)
- [P0] `play()` and `best_move()` lacked post-win termination guards, allowing further stone placements or MCTS searches on an already-won board.

## V2 Remediation & Verification
- Added explicit `if self.winner() != 0:` guards raising `ValueError` in `play()` and returning `None` / raising cleanly in `best_move()`.
- Added post-win regression tests; verified `unittest` and `node --check web/app.js`.
