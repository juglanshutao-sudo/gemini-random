# 悬链线 (Catenary) 与曳物线 (Tractrix) 渐开线几何实验室

- **项目编号**：`catenary-tractrix-involute-studio--gem20a7--p02`（Batch `20261230-gem-20a7` / `P02`）
- **类别**：`A` — 分形几何与交互可视化
- **入口文件**：`index.html`
- **当前状态**：`已完成`（`V3`）

## 简介

交互式微分几何实验室，实时展示悬链线 y=a·cosh(x/a) 与其渐开线曳物线 x=a(t-tanh t), y=a/cosh t 之间的定长切线（恒等于 a）与展开绳长 s=a·sinh|t| 几何关系。

## 迭代记录（V0–V3）

- **V0**：完成历史 304 项目程序化零重叠查重并在 `lab/coordination` 登记立项。
- **V1**：完成核心功能实现、单元测试 / 数值验证脚本与首轮基准图表生成。
- **V2**：独立评审 #1 在 t∈[-2.40, 2.40] 步长 0.01 上数值核验：定长切线误差 max=2.842e-14、切线共线误差 2.663e-16、渐开线绳长误差 1.137e-13，Node 语法校验 PASS。
- **V3**：保持双精度几何推导与实时切线包络可视化，完成文档与归档。

## 参考资料

- [Wolfram MathWorld — Tractrix](https://mathworld.wolfram.com/Tractrix.html)
- [Wolfram MathWorld — Catenary](https://mathworld.wolfram.com/Catenary.html)
- [Manfredo P. do Carmo — Differential Geometry of Curves and Surfaces](https://en.wikipedia.org/wiki/Differential_Geometry_of_Curves_and_Surfaces)
