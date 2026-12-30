# Multi-Scale Truchet & Smith Quarter-Circle Tile Mosaic Studio

- **Project ID**: `truchet-smith-tile-mosaic--gem13f2--p01`
- **Batch**: `20261230-gem-13f2` (`P01`)
- **Category**: `A` — 算法艺术与可视化
- **Stage**: `V3` (`已完成`)
- **Independent Reviews**: `1`

## Overview

Interactive HTML5 Canvas generator for classic 4-orientation Truchet triangles, Smith quarter-circle arcs, and 2-level Carlson multi-scale subdivided tiles with checkerboard parity continuity, seam-coloring, and SVG/PNG export.

## How to Run

Open `index.html` directly in a modern browser (zero build step, 100% offline).

## V0–V3 Iteration Log

- **V0**: Verified 0% overlap against 192 historical projects; registered on `lab/coordination`.
- **V1**: Implemented `index.html` and passed initial syntax/unit tests.
- **V2**: Audited by 1 independent read-only subagent reviewer(s).
- **V3**: Fixed 2-level Carlson multi-scale sub-tile checkerboard parity alternation ((parity ^ sr ^ sc ^ 1) & 1) for seamless foreground/background continuity, restored all 4 orientations for classic Truchet triangles, and clarified 2-level subdivision subtitle.

## References

- [Smith, C. S. (1987) The Tiling Patterns of Sebastien Truchet and the Topology of Structural Hierarchy — Leonardo](https://doi.org/10.2307/1578535)
- [Carlson, C. (2018) Multi-Scale Truchet Patterns — Bridges Conference Proceedings](https://archive.bridgesmathart.org/2018/bridges2018-39.html)
- [Pickover, C. A. (1989) Truchet Tiles and Computer Art — Computers & Graphics](https://en.wikipedia.org/wiki/Truchet_tiles)
