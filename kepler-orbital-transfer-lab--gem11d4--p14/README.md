# Keplerian Hohmann vs Bi-Elliptic Orbital Transfer Delta-v Simulator

- **Project ID**: `kepler-orbital-transfer-lab--gem11d4--p14`
- **Batch**: `20261230-gem-11d4` (`P14`, Category `F`)
- **Entrypoint**: `index.html`
- **Independent Reviews**: 1

## Overview
Interactive HTML5 Canvas astrodynamics simulator comparing two-burn Hohmann transfers against three-burn Bi-Elliptic transfers across radius ratio r2/r1 and intermediate apoapsis rb/r1, backed by Python numerical bisection verification of the 11.9388 and 15.5815 crossover thresholds.

## V0–V3 Iteration Log
- **V0**: Verified 0% overlap against 160 historical projects; registered claim on lab/coordination and branched batch/20261230-gem-11d4 from main.
- **V1**: Built runnable index.html prototype, passed initial syntax/unit tests.
- **V2**: Completed 1 independent read-only subagent review(s) auditing logic, security/edge cases, and statistical fairness.
- **V3**: Corrected the universal bi-elliptic crossover constant from 15.5817 to exact 15.5815 and added numerical bisection verification of the rb->inf crossover (11.9388) in verify_hohmann.py.

## Authoritative References
- [Bate, Mueller & White (1971) Fundamentals of Astrodynamics](https://store.doverpublications.com/0486600610.html)
- [Vallado (2013) Fundamentals of Astrodynamics and Applications (4th ed.)](https://celestrak.org/software/vallado-sw.php)
- [Hoelker & Silber (1959) The Bi-Elliptical Transfer Between Co-Planar Circular Orbits, ABMA DA-TM-2-59](https://en.wikipedia.org/wiki/Bi-elliptic_transfer)
