# Minimum Enclosing Circle (Welzl O(n) Incremental Inspector)

- **Batch / Slot**: `20261231-g27m` / `P13`
- **Domain**: `D` | **Exploration R&D**: `False` | **Real-Demand Utility**: `False`
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `web/index.html`

## 1. Overview & Core Mechanism
Interactive computational geometry inspector and Python library implementing randomized O(n) Welzl's Minimum Enclosing Circle with step-by-step support-set visualization.

**Core Mechanism**: Numerically shifted 3-point circumcircle solver (resistant to large-coordinate catastrophic cancellation), brute-force O(n^4) verification oracle, and CSS-scaled interactive Canvas inspector.

## 2. Verified Reference Projects & Gap Analysis
- https://github.com/rowanwins/smallest-enclosing-circle
- https://github.com/bnslmn/welzl-algorithm-smallest-enclosing-circle/blob/master/README.md
- https://github.com/hbf/miniball

**Gap Analysis**: Library implementations like miniball and smallest-enclosing-circle return only the final circle without exposing Welzl's incremental boundary-set transitions; this tool combines numerically shifted circumcircle math with an interactive step inspector.

## 3. Key Verification Results & Findings
通过暴力 $O(n^4)$ 预言机交叉验证，并针对大坐标偏移与 NaN/Inf 输入完成数值稳定性加固。

## 4. Quick Start & Automated Verification
```bash
python3 -m unittest discover -s tests -v
```
