# Boids Flocking Ecosystem (Toroidal Reynolds Flocking + Predator) (`P01`)

- **Batch**: `20261230-gem-6e1f`
- **Category**: `A`
- **Entrypoint**: `index.html`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 1

## Overview
Interactive HTML5 Canvas toroidal Reynolds Boids simulation with separation, alignment, cohesion, inverse-distance repulsion, live sliders, and predator evasion.

## V2 → V3 Independent Review & Hardening
Reviewer A flagged Euclidean non-toroidal boundary distance discontinuity and constant-vector separation; fixed in V3 with minimum-image torusDelta() across all neighbor/predator loops, inverse-distance separation falloff, and cntV DOM selector cleanup.

## References
- [Reynolds (1987) Flocks, Herds, and Schools: A Distributed Behavioral Model](https://www.red3d.com/cwr/boids/)
- [Daniel Shiffman — The Nature of Code: Autonomous Agents](https://natureofcode.com/autonomous-agents/)
- [Ben Eater — Boids Flocking Simulation](https://eater.net/boids)
