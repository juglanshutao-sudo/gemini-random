# Orbital Gravity Slingshot & Hohmann Transfer Interactive Sandbox

- **Batch**: `20261230-g6f4` | **Slot**: `P10` | **Category**: `A`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `index.html`
- **Reviewers**: 1 independent reviewer (Interactive/AI/Systems)
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`

## Summary
Interactive 2D N-body orbital mechanics and Oberth/gravity-assist sandbox using Velocity-Verlet symplectic integration with real-time energy drift telemetry and Hohmann transfer delta-v calculator.

## Core Mechanism
Symplectic Velocity-Verlet integrator with coincident-body softening guard (eps2>=1e-12), finite input validation, and signed prograde/retrograde Hohmann burn calculator (dv1Signed, dv2Signed, prograde).

## Verified V2/V3 Benchmark & Test Results
Node.js unit tests PASS: verifies symplectic energy conservation, coincident-body singularity guard, finite validation, and signed prograde/retrograde Hohmann delta-v.

## Verified References
- https://pubs.aip.org/aip/jcp/article/76/1/637/397800/A-computer-simulation-method-for-the-calculation
- https://science.nasa.gov/learn/basics-of-space-flight/chapter4-1/
- https://github.com/casaisdev/principia
- https://github.com/ATaylorAerospace/HohmannHET
