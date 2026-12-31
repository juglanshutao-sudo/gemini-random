# Ikeda 光学谐振腔二维混沌映射与 Lyapunov 谱实验室

- **项目 ID**：`ikeda-map-optical-cavity-chaos-lab--gem58d1--p14`
- **所属批次**：`20261231-gem-58d1`（槽位 `P14`）
- **分类**：A · 交互式数学曲线与低维混沌动力系统工作室
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）｜**独立评审人次**：`1`

## 项目简介

纯前端 Ikeda 二维光学谐振腔混沌映射工作室，实时绘制 z_{n+1} = 1 + u(x_n cos t_n − y_n sin t_n) + i·u(x_n sin t_n + y_n cos t_n)（t_n = 0.4 − 6/(1+x_n²+y_n²)）奇异吸引子，支持参数 u 与迭代步数交互调节，附带 `verify_ikeda.py` 验证完整 Lyapunov 谱及面积收缩恒等式 λ₁ + λ₂ = 2·ln(u)（误差 ≤ 5.22e-15）。

## 实测与验收结果

- `python3 verify_ikeda.py` 实测 `λ₁ = +0.43590 / +0.50125 / +0.48455`，`|(λ₁+λ₂) - 2ln(u)| ≤ 5.22e-15`。

## 迭代记录（V0 → V3）

- **V0**：完成历史 912 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 审核 PASS：独立运行 `verify_ikeda.py` 确认三组参数 λ₁ = +0.43590 / +0.50125 / +0.48455，且 `|(λ₁+λ₂) - 2ln(u)| ≤ 5.22e-15`。
- **V3**：完成代码复检与文档归档，光学谐振腔吸引子与 Lyapunov 恒等式校验全部通过。

## 权威参照（≥ 3 项）

- [K. Ikeda (1979) — Multiple-Valued Stationary State and its Instability of the Transmitted Light by a Ring Cavity System, Optics Comm. 30(2)](https://www.sciencedirect.com/science/article/abs/pii/0030401879900907)
- [Hammel, S. M., Jones, C. K. R. T. & Moloney, J. V. (1985) — Global Dynamical Behavior of the Optical Field in a Ring Cavity, JOSA B 2(4)](https://opg.optica.org/josab/abstract.cfm?uri=josab-2-4-552)
- [Wikipedia — Ikeda Map](https://en.wikipedia.org/wiki/Ikeda_map)
