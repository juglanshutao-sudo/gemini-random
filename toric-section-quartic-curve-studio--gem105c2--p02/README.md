# Toric Section 圆环面四次截线（Perseus Spiric Sections）交互工作室

- **项目编号**: `toric-section-quartic-curve-studio--gem105c2--p02`
- **批次**: `20270102-gem-105c2`（槽位 `P02`）
- **分类**: A · 交互几何与数学可视化
- **入口文件**: `index.html`
- **当前阶段**: V3（已完成，独立评审 1 名）

## 项目简介

基于隐式四次方程 (x²+y²+R²-r²+c²)²=4R²(x²+c²) 与 Marching Squares 等值线提取的圆环面截线工作室，覆盖 Hippopede、Booth 双纽线、真 Cassini 卵线（c=r）及纺锤环面（R<r）嵌套双闭环拓扑分类；V3 修复 R<r 分类边界、Cassini 预设参数及鞍点中心符号消歧。

## V0—V3 迭代记录

1. **V0**: 完成全历史 1,664 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2**: 独立评审 A（NEEDS_FIX）：指出 classify(R,r,c) 在纺锤环面 R<r 时误判拓扑；Cassini 预设 c=0.55r 非严格 c=r；Marching Squares 4 交点鞍点未按格心符号消歧。
4. **V3**: classify 改为以 |R-r| 为内切阈值并单独区分 R<r 嵌套双闭环；Cassini 预设修正为 c=r=1.0；Marching Squares 4 交点按格心 fMid 符号精确配对；verify_toric.py 扩充覆盖 R<r 与 xIntercepts 并全部通过。

## 权威参照（≥ 3 项）

- [Wolfram MathWorld — Spiric Section (Toric Section)](https://mathworld.wolfram.com/SpiricSection.html)
- [MathCurve — Spiric Section of Perseus](https://mathcurve.com/courbes2d.gb/spiric/spiric.shtml)
- [Wikipedia — Spiric section & Cassini oval relation (c = r)](https://en.wikipedia.org/wiki/Spiric_section)
