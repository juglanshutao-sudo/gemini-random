# Review Log — P12 (`20270102-g53c`)

## Independent Adversarial Review (R5)
- **[P0]** `web/app.js` was a static stub.
- **[P0]** `best_move(depth)` ran only 1 ply, ignored `depth`, and blindly truncated moves to `[:28]`.
- **[P1]** `apply()` skipped legality verification.

## V2 Remediation & Verification
- Implemented true multi-ply `alphabeta` search honoring `depth` with heuristic move ordering (no blind truncation) and strict move+build validation in `apply()`.
- Built interactive HiDPI Canvas Santorini studio (select worker -> move -> build with level/dome rendering + AI opponent); passed 2/2 unittests and `node --check`.
- Note: Headless Chromium screenshot verification blocked by sandbox zygote (`blocked_by_sandbox_chromium_zygote`).
