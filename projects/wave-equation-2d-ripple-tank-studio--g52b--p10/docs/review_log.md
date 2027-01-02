# Review & Remediation Log — P10 (20270102-g52b)

## Independent Adversarial Review (R5 Studios & Systems QA)
- **[P1]** Python FDTD engine did not reject `NaN`/`Inf`/`bool` parameters for damping, wave speed, or grid coordinates.
- **[P2]** `web/app.js` allocated a fresh offscreen `<canvas>` on every animation frame, causing unnecessary GC churn.

## V2 Remediation & Verification
- Added strict `bool`/`NaN`/`Inf` and CFL stability guards in `src/ripple_tank.py`.
- Cached the offscreen buffer canvas once outside the animation loop in `web/app.js`.
- Verified via `python3 -W error::ResourceWarning -m unittest` and `node --check web/app.js`.
- *Sandbox limitation*: Headless Chromium screenshot verification is `blocked_by_sandbox_chromium_zygote`.
