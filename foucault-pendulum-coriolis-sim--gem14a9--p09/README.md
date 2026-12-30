# Foucault Pendulum Coriolis Precession Physics Simulator

- **Project ID**: `foucault-pendulum-coriolis-sim--gem14a9--p09`
- **Batch**: `20261230-gem-14a9` | **Slot**: `P09` | **Category**: `D (物理仿真与开发工作流)`
- **Entrypoint**: `index.html` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `1`
## Overview

Interactive Foucault Pendulum Coriolis precession simulator visualizing the rotating oscillation plane at configurable latitude (default Paris Panthéon 48.85°N), sidereal period T = 23.9345h / |sin φ|, live precession trace, Pause/Resume control, plus an independent Python numerical verifier.

## V0 → V3 Iteration Log

- **V0**: Verified 0% overlap against 208 historical projects; registered claim on `lab/coordination`.
- **V1**: Built runnable `index.html` prototype and passed initial unit/syntax verification.
- **V2**: Audited by 1 independent read-only subagent reviewer(s).
- **V3**: Switched precession angle to incremental integration (simPrecessRad += -fCor * dt) eliminating phase jumps when dragging latitude or time-scale sliders, added Pause/Resume toggle, and aligned default latitude to 48.85°N.

## Authoritative References

- [Foucault, L. (1851) Démonstration physique du mouvement de rotation de la Terre au moyen du pendule — Comptes Rendus](https://en.wikipedia.org/wiki/Foucault_pendulum)
- [Taylor, J. R. (2005) Classical Mechanics — Ch. 9 Mechanics in Noninertial Frames](https://uscibooks.aip.org/books/classical-mechanics/)
- [Somerville, W. B. (1972) The Description of Foucault's Pendulum — QJRAS](https://ui.adsabs.harvard.edu/abs/1972QJRAS..13...40S)
