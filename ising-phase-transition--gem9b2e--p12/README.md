# Ising Phase Transition Lab (`P12` · Batch `20261230-gem-9b2e`)

- **Category**: `F` | **Status**: `已完成 (V3)` | **Independent Reviews**: `3`
- **Entrypoint**: `ising_lab.py`
- **Exploratory R&D Official Verdict**: `支持`

## Overview
Exploratory R&D Monte Carlo study comparing checkerboard Metropolis vs. Wolff single-cluster dynamics near Onsager Tc=2.2692 across L in {12, 16, 24}, quantifying critical slowing down (12.81x work-normalized speedup) and equilibrium agreement.

## V2 Independent Review & Fixes
3-Reviewer Verdict: 支持 (Unanimous A & C). V2 fix added L%2==0 guard for checkerboard Metropolis and clean Panel-3 x-ticks. Wolff achieves 12.81x speedup at L=24 (11.62x on fresh seeds) with |Delta m|=0.0093 equilibrium agreement.

## References
- [Ulli Wolff (1989) Collective Monte Carlo Updating for Spin Systems (PRL 62, 361)](https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.62.361)
- [Lars Onsager (1944) Crystal Statistics I: A Two-Dimensional Model with an Order-Disorder Transition](https://journals.aps.org/pr/abstract/10.1103/PhysRev.65.117)
- [Alan Sokal (1997) Monte Carlo Methods in Statistical Mechanics: Foundations and New Algorithms](https://link.springer.com/chapter/10.1007/978-1-4899-0319-8_6)
