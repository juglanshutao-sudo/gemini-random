# P03 · Symplectic vs Non-Symplectic Kepler Orbit Integrator Lab (Euler / RK4 / Verlet / Yoshida4)

- **Batch**: `20261230-g3c9` | **Category**: `F` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Tags**: Exploration R&D
- **Independent Review**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Visual Verification**: `verified_via_view_file`

## Overview
Equal-force-evaluation benchmark comparing Forward Euler, RK4, Velocity Verlet, and 4th-order Yoshida symplectic integrators on eccentric Kepler orbits (e=0.1, 0.6, 0.85).

## Core Mechanism
Equal force evaluations per orbit (`evals_per_orbit` = 360 or 960), mu-aware orbital period, explicit escape detection (E >= 0), and continuous unwrapped signed periapsis precession tracking.

## Key Results & Verification
- **At `e=0.85`, 960 force evals/orbit**:
  - `Euler`: escapes (`E >= 0`, rel energy error `1.3364`).
  - `RK4`: suffers secular energy drift (`0.94899` final rel energy error, `0.0341` angular momentum error).
  - `VelocityVerlet`: bounded energy oscillation (`0.0191` final rel error) and machine-precision angular momentum (`2.68e-14`), at the cost of `-0.1799 rad` periapsis precession.
  - `Yoshida4`: `0.00359` max rel energy error, `2.00e-14` angular momentum error, and `-0.1342 rad` precession.

## Quick Start & Tests
```bash
# Run tests
python3 -m unittest discover -s tests -v
```
Entry point: `src/run_benchmark.py`

## Verified References
- https://github.com/hannorein/rebound
- https://hal.science/hal-04957214v1/file/hairer2003.pdf
- https://github.com/patrick-kidger/diffrax

## Iteration & Audit Trail
- Independent adversarial review: [docs/review.md](./docs/review.md)
- V0–V3 iteration log: [docs/iterations.md](./docs/iterations.md)
