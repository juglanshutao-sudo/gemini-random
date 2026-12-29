# Abelian Sandpile Self-Organized Criticality Lab (`sandpile-avalanche-lab--gem5d7b--p01`)

- **Batch**: `20261230-gem-5d7b` | **Slot**: `P01` | **Category**: `A`
- **Entrypoint**: `index.html` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `1`

## Summary
Interactive 2D Bak–Tang–Wiesenfeld Abelian sandpile simulator with toppling heatmaps, log-log avalanche distribution, and power-law slope estimator.

## Independent Review & V3 Iteration
Reviewer A identified quad/identity single-grain drop symmetry bug, multi-grain histogram contamination, unnormalized plot vs slope estimator, and per-frame canvas allocation; all fixed in V3.

## References
- [Bak, Tang & Wiesenfeld (1987) Self-Organized Criticality, PRL 59:381](https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.59.381)
- [Dhar (1990) Self-Organized Critical State of Sandpile Automaton Models, PRL 64:1613](https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.64.1613)
- [Levine & Peres (2009) Strong Spherical Asymptotics for Rotor-Router & Sandpile](https://arxiv.org/abs/0704.0688)
