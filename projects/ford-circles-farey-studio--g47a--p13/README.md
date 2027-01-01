# Ford Circles & Farey Sequence Tangency Studio

- **Batch / Slot**: `20270101-g47a` / `P13`
- **Category**: `D` | **Exploration R&D**: `False` | **Real-Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)
- **Independent Adversarial Review**: R5 (c_8683272480e71a09 Studios & Engines QA)

## Overview
Interactive HiDPI Canvas number-theory studio visualizing Farey sequences `F_n`, mediant generation, and mutually tangent Ford circles centered at `(p/q, 1/(2q^2))` with radius `1/(2q^2)` plus interactive pan/zoom and tangency verification.

## Verified V2/V3 Highlights
- Exact Stern-Brocot / Farey sequence generation and Euclidean tangency verification `|p1*q2 - p2*q1| == 1` (`2/2` unit tests PASS).
- R5 V2 hardening: rejects `q <= 0`, floats, and bools in Python `ford_circle()` and `farey_sequence()`; adds `.stats { white-space: pre-line; }`.

## Reference Projects & Gap Analysis
- **[Wolfram Demonstrations: Ford Circles](https://demonstrations.wolfram.com/FordCircles/)** — Gap: Requires Wolfram CDF player; does not run natively in modern browsers with smooth HiDPI pan/zoom.
- **[Numberphile / Wikipedia Ford Circles Gallery](https://en.wikipedia.org/wiki/Ford_circle)** — Gap: Static SVG illustrations without interactive order sliders, zoomable mediant inspection, or verified Python tangency tests.
- **[Desmos Ford Circles](https://www.desmos.com/)** — Gap: Limited by expression count for higher Farey orders; lacks dedicated tangency-pair inspector.

## Verification
```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
See `docs/review_log.md` for full independent adversarial review findings and V2 remediations.
