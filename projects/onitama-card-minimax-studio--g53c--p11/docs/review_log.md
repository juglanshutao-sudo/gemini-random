# Review Log — P11 (`20270102-g53c`)

## Independent Adversarial Review (R5)
- **[P0]** `web/app.js` was a static preview rather than a playable game.
- **[P1]** `apply()` did not verify move legality against `legal_moves()`.

## V2 Remediation & Verification
- Added strict move legality validation in `OnitamaState.apply()` raising `ValueError` on illegal moves.
- Built full playable HiDPI Canvas Onitama studio (card selection, piece selection, legal target highlights, card rotation, live alpha-beta AI opponent, reset/undo); passed 2/2 unittests and `node --check`.
- Note: Headless Chromium screenshot verification blocked by sandbox zygote (`blocked_by_sandbox_chromium_zygote`).
