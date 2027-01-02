# Hügelschäffer 卵形三次代数曲线交互几何与面积积分工作室

- **项目 ID**: `hugelschaffer-egg-curve-studio--gem111i8--p01`
- **所属批次**: `20270102-gem-111i8`（槽位 `P01`，类别 `A · 解析几何与非线性动力学仿真`）
- **入口文件**: `index.html`
- **当前状态**: `已完成（V3）`｜**独立评审**: `1 名`

## 项目简介

基于 Hügelschäffer (1948) 卵形曲线方程 x²/a² + y²/(b²·(1+w·x)) = 1（及同心双圆牛顿构造）的交互式几何工作室，支持参数 a, b, w 实时调节、自适应画布缩放（V3 修复大参数裁切）、Gauss-Legendre 数值面积/周长/偏心率实时计算与极值点标注。

## 运行方式

直接在现代浏览器中打开 `index.html` 即可交互运行（零外部构建依赖）。

## V0–V3 迭代与独立评审记录

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（A）给出 MINOR_FIX：指出大参数 a/b 下固定像素比例尺易导致曲线超出画布视口。
- **V3**: 按评审意见重构自适应画布缩放逻辑 sc = Math.min(halfW/(maxX*1.2), halfH/(maxY*1.25))，覆盖全参数范围无裁切。

## 权威参照（≥ 3 条）

- [Hügelschäffer, F. (1948) — Zur Geometrie der Eilinien (Konstruktion von Eikurven)](https://mathcurve.com/courbes2d.gb/oeuf/oeuf.shtml)
- [Narushin, V. G., Romanov, M. N., & Griffin, D. K. (2021) — Egg and math: introducing a universal formula for egg shape (Annals of the NYAS)](https://doi.org/10.1111/nyas.14680)
- [Wolfram MathWorld — Egg Curve & Hügelschäffer Ovoid](https://mathworld.wolfram.com/EggCurve.html)
