# Bentley-Ottmann Sweep-Line Segment Intersection Engine & Inspector

**Batch**: `20261231-g26f` | **Slot**: `P13` | **Domain**: `D` | **Category**: `interactive` | **Status**: `V3`

## Overview
Degeneracy-safe Bentley-Ottmann sweep-line segment intersection engine with co-located event clustering, brute-force oracle verification, and interactive HTML5 Canvas sweep-line scrubber.

## Quick Start & Verification
```bash
# Open web/index.html in a modern browser
node --check web/app.js
python3 -m unittest discover -s tests -v
```

## V2 Independent Review & Remediations
Reviewers: R5 (Systems & Interactive QA)

- Rebuilt bentley_ottmann() to batch simultaneous x-events, cluster active segments sharing y(x), explicitly sweep vertical segments, and detect collinear overlaps.
- Added comprehensive degeneracy unit tests covering vertical crossings, 4-way simultaneous intersections, and collinear overlaps verified 1:1 against brute-force oracle.

## Verified References
- [Bentley & Ottmann (1979) — Algorithms for Reporting and Counting Geometric Intersections (IEEE TC)](https://www.computer.org/csdl/journal/tc/1979/09/01675432/13rRUwdrdRt)
- [Wikipedia — Bentley-Ottmann algorithm](https://en.wikipedia.org/wiki/Bentley%E2%80%93Ottmann_algorithm)
- [Wikipedia — Multiple line segment intersection](https://en.wikipedia.org/wiki/Multiple_line_segment_intersection)
