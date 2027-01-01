# 施泰纳三尖瓣线 (Steiner Deltoid / Tricuspoid) 滚动圆与四次隐式方程交互工作室

- **项目编号**：`tricuspoid-steiner-deltoid-studio--gem91n6--p02`（批次 `20270101-gem-91n6` · 槽位 `P02`）
- **分类**：`A` — 数学/几何/物理交互工作室
- **迭代状态**：`V3` 已完成（独立评审数：`1`）

## 简介与核心结果

交互式可视化内摆线三尖瓣曲线 x = a(2cos t + cos 2t), y = a(2sin t - sin 2t)，实时校验四次隐式方程残差（a=1.4 时最大残差 2.98e-13）、Simpson 弧长（22.400000 = 16a）与包围面积（12.315043 = 2πa²）。

## 快速运行

- 入口文件：`index.html`
- 运行方式：在浏览器打开 `index.html`

## V0–V3 迭代与独立评审修复

- **V0**：完成历史批次去重登记与权威参照调研。
- **V1**：完成核心功能实现、单元测试/验证器/12 种子基准实验。
- **V2**：由 1 名独立只读子智能体执行代码与实验审查。
- **V3**：根据独立评审移除未使用的死代码 speed() 函数，并将画布缩放改为随参数 a 动态计算以避免 a=1.6 时外尖点裁切。

## 权威参照（References）

- [MathWorld — Deltoid (Steiner's Hypocycloid)](https://mathworld.wolfram.com/Deltoid.html)
- [MacTutor History of Mathematics — Tricuspoid](https://mathshistory.st-andrews.ac.uk/Curves/Tricuspoid/)
- [E. H. Lockwood, A Book of Curves (Cambridge University Press, 1961)](https://archive.org/details/bookofcurves0000lock)
