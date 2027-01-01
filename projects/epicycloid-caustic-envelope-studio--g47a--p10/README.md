# Epicycloid & Optical Caustic Envelope Studio

- **Batch / Slot**: `20270101-g47a` / `P10`
- **Category**: `A` | **Exploration R&D**: `False` | **Real-Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)
- **Independent Adversarial Review**: R5 (c_8683272480e71a09 Studios & Engines QA)

## Overview
Interactive HiDPI Canvas geometry studio and Python analytical engine exploring epicycloids (Cardioid, Nephroid, Ranunculoid) and modular-multiplication optical caustic envelopes (`k -> m*k mod N`) with closed-form arc length, enclosed area, and cusp invariants.

## Verified V2/V3 Highlights
- Closed-form Python verification of epicycloid arc length `8*r*(k+1)` against numerical quadrature and cardioid cusp geometry (`3/3` unit tests PASS).
- R5 V2 hardening: rejects `NaN`/`Inf`/bool parameters in Python engine, stops `requestAnimationFrame` loop cleanly when paused (zero idle CPU burn), and adds `.stats { white-space: pre-line; }`.

## Reference Projects & Gap Analysis
- **[Desmos Graphing Calculator](https://www.desmos.com/calculator)** — Gap: General parametric plotter; does not couple rolling-circle kinematics with modular chord caustic envelopes and closed-form cusp/area telemetry.
- **[GeoGebra](https://www.geogebra.org/)** — Gap: Manual construction required to link epicycloid rolling circles with `N`-point modular caustic envelopes.
- **[Mathologer Times Tables Cardioid Visualizer](https://www.youtube.com/watch?v=qhbuKbxJsk8)** — Gap: Inspirational mathematical demonstration; this studio unifies real-time rolling-circle kinematics, caustic chords, and verified Python analytical geometry.

## Verification
```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
See `docs/review_log.md` for full independent adversarial review findings and V2 remediations.
