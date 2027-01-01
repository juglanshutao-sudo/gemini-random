# Review & Remediation Log — P13 (20270102-g52b)

## Independent Adversarial Review (R5 Studios & Systems QA)
- **[P1]** Board dimension parameters accepted `bool` values (`True`/`False`) and non-positive (`<= 0`) widths/heights without raising `ValueError`.

## V2 Remediation & Verification
- Added strict integer validation (`not isinstance(v, bool) and v > 0`) for board dimensions and solver limits in `src/pentomino_dlx.py`.
- Verified via `python3 -W error::ResourceWarning -m unittest` and `node --check web/app.js`.
- *Sandbox limitation*: Headless Chromium screenshot verification is `blocked_by_sandbox_chromium_zygote`.
