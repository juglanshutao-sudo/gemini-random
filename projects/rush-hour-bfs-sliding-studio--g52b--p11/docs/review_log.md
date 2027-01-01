# Review & Remediation Log — P11 (20270102-g52b)

## Independent Adversarial Review (R5 Studios & Systems QA)
- **[P0]** Missing target vehicle `'X'` raised unhandled `StopIteration` inside `is_solved()`.
- **[P2]** Duplicate vehicle IDs and `bool` coordinates (`True`/`False`) were not rejected during board construction.

## V2 Remediation & Verification
- Enforced explicit presence of target car `'X'`, unique vehicle IDs, non-bool integer coordinates, and overlap/bounds validation in `src/rush_hour.py`.
- Verified via `python3 -W error::ResourceWarning -m unittest` and `node --check web/app.js`.
- *Sandbox limitation*: Headless Chromium screenshot verification is `blocked_by_sandbox_chromium_zygote`.
