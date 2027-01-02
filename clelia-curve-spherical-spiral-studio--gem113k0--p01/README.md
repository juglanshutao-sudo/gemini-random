# P01 · Clelia Curve 克莱利亚球面螺旋曲线交互工作室

- **项目 ID**: `clelia-curve-spherical-spiral-studio--gem113k0--p01`
- **所属批次**: `20270102-gem-113k0` (`gem113k0`)
- **分类**: `A` — 数学曲线与解析几何交互可视化
- **入口文件**: `index.html`
- **迭代阶段**: `V3`（已完成）
- **独立评审数**: `1`

## 项目简介

纯前端 Canvas 交互几何工作室，实时绘制球面克莱利亚螺旋曲线 x=R·cos(cφ)cos(φ)、y=R·cos(cφ)sin(φ)、z=R·sin(cφ)，支持多预设与方位角旋转，并内置 Simpson/梯形弧长数值对照（c=0.25, R=1 时 L=8.814276，相对偏差 1.01e-15，球面残差 ≤2.22e-16）。

## 迭代记录（V0–V3）

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（A）给出 PASS：球面方程、速度解析式 ds/dφ 与 Simpson 弧长核验均通过（relDiff=1.01e-15），建议在 arcLengthVerify 中补充 c<=0 边界守卫。
- **V3**: 在 arcLengthVerify 中增加 c>0、R>0 与偶数 N 边界守卫，经 Node VM 回归核验通过。

## 权威参照（≥3）

- [MathCurve — Clelia Curves (Courbes de Clélie)](https://mathcurve.com/courbes3d.gb/clelie/clelie.shtml)
- [Wolfram MathWorld — Clelia Curve](https://mathworld.wolfram.com/CleliaCurve.html)
- [MacTutor History of Mathematics — Guido Grandi (1728)](https://mathshistory.st-andrews.ac.uk/Biographies/Grandi/)
