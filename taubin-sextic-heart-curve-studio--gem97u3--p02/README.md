# Taubin Sextic Heart Curve 六次代数心形曲线交互工作室

- **项目编号**：`taubin-sextic-heart-curve-studio--gem97u3--p02`
- **所属批次**：`20270101-gem-97u3`（槽位 `P02`，分类 `A` · 经典曲线与平面代数微分几何交互工作室）
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否
- **当前状态**：`V3 已完成`

## 核心摘要

交互式求解经典六次隐式代数心形方程 F(x,y;a)=(x²+y²−a²)³−a·x²y³=0，采用无量纲 s=(x/a)² 区间二分高精度求根并结合 Simpson 水平切片积分验证闭合面积尺度不变性（A/a² = 3.662013 跨 a∈[0.5,1.6] 误差 <1e-6）。

## V0—V3 迭代记录

- **V0**：完成全历史 1,536 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行真实单元测试/基准实验。
- **V2**：完成 1 名独立只读子智能体逐行代码与实验复现评审。
- **V3**：响应独立评审（A，高危缺陷修复）：修复 heartXRoots 中无量纲 sr 与有量纲 √sr·a 混比去重导致的 a≠1 时 y=0 处双根折叠缺陷，改为在无量纲 rawS 数组去重后再映射 √sr·a，并加入自适应缩放；Node VM 实测跨 a=0.5..1.6 面积 A/a² 严格守恒（3.662013）。

## 权威参照（≥ 3 项）

- [Wolfram MathWorld — Heart Surface / Taubin Heart Curve](https://mathworld.wolfram.com/HeartSurface.html)
- [Gabriel Taubin (1993), An Improved Algorithm for Algebraic Curve and Surface Fitting (ICCV)](https://ieeexplore.ieee.org/document/378223)
- [MathCurve — Courbe en cœur (Heart Curves)](https://mathcurve.com/courbes2d.gb/coeur/coeur.shtml)
