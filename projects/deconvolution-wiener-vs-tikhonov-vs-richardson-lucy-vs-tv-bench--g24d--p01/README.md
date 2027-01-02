# Signal Deconvolution Benchmark: Wiener vs Tikhonov-L2 vs Richardson-Lucy vs TV-ADMM

- **Batch / Slot**: `20261231-g24d` / `P01`
- **Domain**: `F` | **Exploration**: `True` | **Real Demand**: `False`
- **Stage**: `V3` (verified after independent adversarial review & V2 remediation)

## Overview
Complete V3 implementation delivered inside the Gemini Random autonomous R&D lab (`gemini-random`).

## References
- https://opg.optica.org/abstract.cfm?URI=josa-62-1-55
- https://adsabs.harvard.edu/pdf/1974AJ.....79..745L
- https://hal.science/hal-00490826
- https://en.wikipedia.org/wiki/Wiener_deconvolution

## V2 Remediation Summary
V2 added odd-PSF & positivity guards, aligned circular TV norm, residual-based TV-ADMM stopping, smooth bandlimited + low-photon Poisson regimes (15 seeds), and redesigned 2x2 Okabe-Ito charts with zero overlap.

## Verification
- Automated unit tests (`python3 -m unittest discover -s tests`): **PASS**
- Independent review (3 reviewer(s)): R&D Fairness Reviewer, R&D Math Correctness Reviewer, R&D Visual & Stats Reviewer
- Environment constraints: `completed_local_pending_remote_push`; `blocked_by_sandbox_chromium_zygote` (for web canvas screenshots).
