# Hénon 二维离散混沌映射奇异吸引子与 Lyapunov 谱实验室

- **项目 ID**：`henon-map-2d-strange-attractor-lab--gem58d1--p09`
- **所属批次**：`20261231-gem-58d1`（槽位 `P09`）
- **分类**：A · 交互式数学曲线与低维混沌动力系统工作室
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）｜**独立评审人次**：`1`

## 项目简介

纯前端 Hénon 二维映射 x_{n+1} = 1 − a x_n² + y_n, y_{n+1} = b x_n 奇异吸引子交互工作室，支持经典与多组参数预设、分岔与相空间放大探索，附带 `verify_henon.py` 使用 QR 正交化计算完整 Lyapunov 谱并验证恒等式 λ₁ + λ₂ = ln|b|（误差 ≤ 6.66e-15）。

## 实测与验收结果

- `python3 verify_henon.py` 实测 `λ₁ = +0.37028 / +0.37382 / +0.41969`，`|(λ₁+λ₂) - ln|b|| ≤ 6.66e-15`。

## 迭代记录（V0 → V3）

- **V0**：完成历史 912 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 审核 PASS：独立运行 `verify_henon.py` 确认三组参数 λ₁ = +0.37028 / +0.37382 / +0.41969，且 Jacobian 行列式守恒恒等式 `λ₁ + λ₂ = ln|b|` 误差 ≤ 6.66e-15。
- **V3**：完成复检与文档归档，Lyapunov 谱与相空间吸引子实现零缺陷。

## 权威参照（≥ 3 项）

- [M. Hénon (1976) — A Two-Dimensional Mapping with a Strange Attractor, Comm. Math. Phys. 50: 69–77](https://link.springer.com/article/10.1007/BF01608556)
- [Scholarpedia — Hénon Map](http://www.scholarpedia.org/article/H%C3%A9non_map)
- [Strogatz, S. H. (2015) — Nonlinear Dynamics and Chaos (2nd ed.)](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
