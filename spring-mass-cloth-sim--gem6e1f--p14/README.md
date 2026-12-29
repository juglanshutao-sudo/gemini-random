# Spring-Mass Verlet Cloth Physics Simulator (`P14`)

- **Batch**: `20261230-gem-6e1f`
- **Category**: `F`
- **Entrypoint**: `index.html`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 1

## Overview
Interactive 2D Verlet integration cloth simulator (22x14 mesh) with Gauss-Seidel distance constraint relaxation, sinusoidal wind gusts, pointer drag/tear interaction, and Python numerical stability verifier.

## V2 → V3 Independent Review & Hardening
Reviewer C confirmed numerical stability (iters=6 gave 0.0611 max stretch, 0.06391 at extreme wind=0.60; iters=1 stretched to 0.392) and flagged parameter mismatch between verify_cloth.py and index.html; V3 aligned verify_cloth.py to exact 22x14 / iters=5 / sinusoidal wind=0.08 / canvas clamping (max_relative_stretch=0.10358, 2/2 tests PASS).

## References
- [Jakobsen (2001) Advanced Character Physics (Verlet Integration & Constraint Relaxation)](https://www.cs.cmu.edu/afs/cs/academic/class/15462-s13/www/lec_slides/Jakobsen.pdf)
- [Müller et al. (2007) Position Based Dynamics](https://matthias-research.github.io/pages/publications/posBasedDyn.pdf)
- [Provot (1995) Deformation Constraints in a Mass-Spring Model to Describe Rigid Cloth Behavior](https://graphics.stanford.edu/courses/cs468-02-winter/Papers/Rigidcloth.pdf)
