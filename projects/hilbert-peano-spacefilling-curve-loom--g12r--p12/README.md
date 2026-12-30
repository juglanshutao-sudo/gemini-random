# Hilbert, Peano & Morton Space-Filling Curve Loom

- **批次 / 槽位**: `20261230-g12r` / `P12`
- **类别 / 标签**: `B` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `index.html`
- **独立评审**: 1 独立评审 (Interactive/Visual/Systems)
- **视觉复验**: `blocked_by_sandbox_chromium_zygote`

## 项目简介

Interactive SVG space-filling curve loom implementing exact 1D-to-2D and 2D-to-1D bijections for Hilbert (2^k), Peano (3^k), and Morton/Z-Order (2^k) curves with L1 step-locality comparison.

## 核心机制

Exact forward/inverse bijections for Hilbert (hilbertD2XY/XY2D), Peano (peanoD2XY/XY2D on 3^k x 3^k with exact unit L1 jump = 1.0), and Morton (mortonD2XY/XY2D), integer order bounds validation, and interactive curve/order switcher UI.

## V2–V3 实测结果与验收结论

Node ESM V2 tests PASS: 100% exact round-trip bijections verified for Hilbert (orders 1-4), Peano (orders 1-3, 3^k x 3^k), and Morton (order 3); mean L1 step jump = 1.000 for Hilbert & Peano vs >1.5 for Morton.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER missing Peano curve by implementing peanoD2XY and peanoXY2D on 3^k x 3^k grids and wiring 'peano' into generateCurve and index.html.
- Added mortonXY2D inverse bijection, integer order validation helper, and interactive curve/order selector + L1 locality readout in index.html.

## 参考项目与文献

- https://webhomes.maths.ed.ac.uk/~v1ranick/papers/peano.pdf
- https://cs.arizona.edu/~bkmoon/papers/tkde-hilbert.pdf
- https://en.wikipedia.org/wiki/Space-filling_curve
- https://github.com/galtay/hilbertcurve
- https://github.com/Jsewill/morton
