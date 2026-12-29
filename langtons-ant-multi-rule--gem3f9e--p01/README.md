# Multi-Rule Langton's Ant & Turmite Symmetry Lab (`langtons-ant-multi-rule--gem3f9e--p01`)

- **Batch**: `20261230-gem-3f9e` · **Slot**: `P01` · **Category**: `A`
- **Entrypoint**: `index.html` · **Independent Reviews**: `1`

## Overview
Interactive 2D multi-state Langton's Ant cellular automaton on a 130x130 torus supporting arbitrary L/R rule strings (RL, RLR, LLRR, LLRRRLRLRLLR) with live step acceleration and active-cell metrics.

## Independent Audit & V3 Iteration
Reviewer A audited all 14 DOM IDs, toroidal transition rules, and active-cell accounting (0 Critical/Major; minor ImageData allocation & rule-truncation UX notes recorded).

## References
- [Langton, C. G. (1986) Studying Artificial Life with Cellular Automata, Physica D](https://doi.org/10.1016/0167-2789(86)90237-X)
- [Gale, Propp, Sutherland & Troubetzkoy (1995) Further Travels with My Ant, Mathematical Intelligencer](https://arxiv.org/abs/math/9501233)
- [Golly: Open-Source Cellular Automaton Explorer](https://golly.sourceforge.io/)
