# Adversarial Review & Remediation Log (20261231-g39c / P02)

## 1. Reference Benchmark & Gap Analysis
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

- 参照上述真实优秀项目的架构、边界校验与可复现标准，识别出 V1 在算法公平性/数值边界/配置绕过/交互体验上的关键差距，并在 V2 中逐项补齐。

## 2. Independent Adversarial Review Summary
- **Coverage**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **Findings & V2 Fixes**: R2 发现 V1 FBP 振幅放大 2× 被 clip 掩盖的 P0 缺陷；R1 发现 Sweep 2 中 CGLS 使用噪声先知 σ 且存在逆犯罪；R3 指出 Panel D 中 FBP 标签上下颠倒导致引线交叉。V2 全部彻底整改并通过圆盘振幅回归与图表视觉复验。

## 3. V2 Re-Verification Evidence
- **Unit Tests**: Passed (`unittest` incl. newly added regression tests).
- **Visual / Static Verification**: `passed_real_png_visual_inspection`.
- **Environment Constraints**: Local sandbox lacks GitHub PAT (`completed_local_pending_remote_push`); headless Chromium zygote is blocked in sandbox so Web studios are verified via `node --check web/app.js` + Python `unittest`, while all 4 Exploration benchmark PNGs were visually inspected in both V1 and V2.
