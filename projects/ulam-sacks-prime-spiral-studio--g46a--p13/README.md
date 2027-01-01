# 乌拉姆素数螺旋与萨克斯阿基米德螺旋及欧拉多项式工作室

- **Batch / Slot**: `20270101-g46a` / `P13`
- **Category**: `D` | **Exploration**: `False` | **Real-Demand**: `False`
- **Entry Point**: `web/index.html`
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

在统一 Canvas 工作室中对比 Ulam 正方形素数螺旋与 Sacks 阿基米德螺旋（$r=\sqrt{n},\theta=2\pi\sqrt{n}$），高亮欧拉素数多项式 $n^2+n+41$ 连续 40 项素数轨迹，并配套 $O(1)$ 精确整数坐标核心。

## Core Mechanism & Verified V2 Results

V2 采纳 R5 P1 建议，将 `ulam_coord` 的浮点 `math.sqrt` 替换为精确整数 `k = (math.isqrt(n - 1) + 1) // 2`，消除 $n \ge 2^{53}$ 附近的奇数平方舍入错位；前端补充 HiDPI 缩放，单测新增 $2^{53}$ 超大整数坐标与 Sacks 坐标回归验证。

## Reference Projects & Gap Analysis

- https://github.com/sagemath/sage
- https://github.com/kimwalisch/primesieve
- https://github.com/sympy/sympy

**Gap Analysis**: 相较 primesieve 的分段 SIMD 筛法与 SageMath 可视化，本工具零依赖支持浏览器实时切换 Ulam/Sacks 螺旋与欧拉轨迹，尚未支持自定义二次多项式系数对比。

## Adversarial Review & Verification

- **Review Coverage**: 1 independent reviewer (R5 Interactive Studios & Systems QA)
- **Review Summary**: R5 发现 ulam_coord 在 2^53 附近存在 float64 精度丢失及前端缺 HiDPI 缩放。V2 改用 math.isqrt 精确整数公式并补齐 HiDPI 与大整数单测（2/2 通过，`node --check` 通过）。
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`

## Quick Start

```bash
python3 -m unittest discover -s tests -v
```
