# P01 · Maclaurin Sectrix (麦克劳林三等分角线) 极坐标与三等分角几何实验室

- **项目 ID**：`maclaurin-sectrix-polar-studio--gem74w8--p01`
- **所属批次**：`20270101-gem-74w8`（`gem74w8`）
- **分类**：A · 交互几何、混沌动力学与可视化实验室
- **状态**：已完成（V3）
- **独立评审人数**：1 名
- **入口文件**：`index.html`
## 项目简介

交互式麦克劳林三等分角线 r(θ)=a·sec(θ/3) 极坐标几何工作室，支持参数 a 与角域调控、渐近线 x=a·3^(3/2)/2 实时标注、中心有限差分曲率估计及三等分角构造残差验证（角度差按 π 折返取模）。

## V0–V3 迭代与独立评审记录

1. **V0**：完成历史 1,168 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值验证/12 种子基准实验。
3. **V2（独立评审）**：独立评审员 A 评 PASS_WITH_MINOR：核验极坐标方程与三等分角几何性质正确；指出 sectrixDerivs 注释与中心有限差分实现不一致，且 angleSectionResidual 角度差未对 π 折返。
4. **V3（修复与复验）**：将 sectrixDerivs 注释修正为步长 h=1e-5 的中心有限差分说明，并在 angleSectionResidual 中对角度差执行模 π 折返，消除 ±π/2 跳变误差。

## 运行方式

在浏览器打开 `index.html`，拖动参数滑块调节尺度 a 与极角范围，实时观察曲线分支、渐近线与三等分角残差。

## 权威参考资料

- [MacTutor History of Mathematics — Trisectrix of Maclaurin](https://mathshistory.st-andrews.ac.uk/Curves/Trisectrix/)
- [Wolfram MathWorld — Maclaurin Trisectrix](https://mathworld.wolfram.com/MaclaurinTrisectrix.html)
- [Wikipedia — Trisectrix of Maclaurin](https://en.wikipedia.org/wiki/Trisectrix_of_Maclaurin)
