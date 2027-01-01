# Review & Remediation Log — P12 (20270102-g52b)

## Independent Adversarial Review (R5 Studios & Systems QA)
- **[P0]** `best_move(depth<=0)` caused unbounded recursion (`RecursionError`).
- **[P0]** Unvalidated `scores`, `turn`, and `bool` pit/score values allowed corrupted game states.

## V2 Remediation & Verification
- Enforced `depth >= 1` (rejecting `bool` and `<= 0`) in `best_move()`, plus strict validation of 12 non-negative integer pits, 2 non-negative integer scores, and `turn in (0, 1)`.
- Verified via `python3 -W error::ResourceWarning -m unittest` and `node --check web/app.js`.
- *Sandbox limitation*: Headless Chromium screenshot verification is `blocked_by_sandbox_chromium_zygote`.
