# 康托尘、曼德布罗集与朱利亚逃逸时间分形交互工作室

- **批次 / 槽位**: `20261231-g38b` / `P12`
- **分类**: `A` | **探索研发**: `False` | **真实需求**: `False`
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `web/index.html`

## 简介
融合 2D Cantor Dust 迭代细分、Mandelbrot 与 Julia 平滑逃逸时间着色的分形交互工作室，支持实时参数探索、SVG 矢量导出与 Python 数值基准核验。

## 核心机制与 V2 整改实测
V2 修复平滑逃逸计数在逃逸半径边界可能为负的问题及负数 SVG 尺寸参数校验，并通过 Python 单测与 node --check 复验。

## 参照项目与差距分析
- https://github.com/pmiloslavsky/strange_attractor_visualizer
- https://github.com/numpy/numpy
- https://github.com/scipy/scipy

**差距分析**: 常见分形网页缺少平滑逃逸数值内核与 Cantor Dust 矢量导出组合；本作品将三类经典分形与可验证 Python 内核统一于单工作台。

## 独立对抗评审摘要
- **评审覆盖**: 1 independent adversarial reviewer (R5 Functional & Code QA)
- **视觉检查**: `blocked_by_sandbox_chromium_zygote`
- **结论**: R5 指出平滑逃逸公式在极小 |z| 或低迭代下可能出现负值，以及 SVG 尺寸未校验正数。V2 全部修复并补充边界测试。

## 本地运行与测试
```bash
python3 -m unittest discover -s tests -v
```
