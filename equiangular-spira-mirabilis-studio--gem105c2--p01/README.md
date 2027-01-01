# Spira Mirabilis 等角对数螺线与渐屈线自相似工作室

- **项目编号**: `equiangular-spira-mirabilis-studio--gem105c2--p01`
- **批次**: `20270102-gem-105c2`（槽位 `P01`）
- **分类**: A · 交互几何与数学可视化
- **入口文件**: `index.html`
- **当前阶段**: V3（已完成，独立评审 1 名）

## 项目简介

交互式等角对数螺线 r(θ)=a·e^(bθ) 几何工作室，实时渲染主曲线、+90° 自相似渐屈线（Evolute）、垂足曲线（Pedal Curve）及采样点密切圆与等角切线，验证恒定切向角 ψ=arccot(b)；V3 补充 arcLength 在 b→0 极限的防除零保护。

## V0—V3 迭代记录

1. **V0**: 完成全历史 1,664 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2**: 独立评审 A（PASS）：确认垂足点误差 <= 7.16e-15、渐屈线正交误差 <= 4.44e-16、DOM 安全；建议为 SpiraMath.arcLength 增加 b=0 极限保护。
4. **V3**: 在 SpiraMath.arcLength 中加入 |b| < 1e-12 极限退化分支 a·|t1-t0|，重跑 verify_spira.py 通过。

## 权威参照（≥ 3 项）

- [Wolfram MathWorld — Logarithmic Spiral (Spira Mirabilis)](https://mathworld.wolfram.com/LogarithmicSpiral.html)
- [MathCurve — Logarithmic Spiral & Evolute Self-Similarity](https://mathcurve.com/courbes2d.gb/logarithmic/logarithmic.shtml)
- [MacTutor History of Mathematics — Equiangular Spiral](https://mathshistory.st-andrews.ac.uk/Curves/Equiangular/)
