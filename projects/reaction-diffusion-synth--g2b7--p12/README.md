# Gray-Scott 2D Reaction-Diffusion PDE Canvas + WebAudio Spectral Synth

- **Batch / Slot**: `20261230-g2b7` / `P12`
- **Category**: `B` | **Exploration**: `False` | **Real-Demand**: `False`
- **Stage**: `V3` (Reviewed & Verified)
- **References**: Karl Sims RD Tool, pmneila/jsexp, amandaghassaei/gpu-io

## V2–V3 Review Fixes
Derived dynamic CFL dt clamp from max(Du, Dv) and added AudioContext.resume() + cancelScheduledValues click-free ramping.
