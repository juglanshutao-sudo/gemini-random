# Tinkerbell 二维离散混沌映射相图与完整 Lyapunov 谱实验室

- **项目编号**：`tinkerbell-2d-discrete-chaos-map-lab--gem64k7--p14`
- **所属批次**：`20261231-gem-64k7`（槽位 `P14`）
- **分类**：A · 数学曲线、几何与物理动力交互工作室
- **状态**：已完成（V3）
- **入口文件**：`index.html`

## 项目概述

交互式 Tinkerbell 二维离散混沌映射工作室，采用等比坐标渲染 35,000 次迭代奇异吸引子，配套 Python 雅可比 QR 验证器（经典参数 λ₁=+0.20033, λ₂=−0.50441, sum=−0.30408）。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 1,008 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS_WITH_FIXES：运行 verify_tinkerbell.py 确认三组预设完整 Lyapunov 谱均精确吻合，指出前端 X/Y 缩放非等比（200 vs 150）且未展示已验证的 λ₁/λ₂ 数值。
- **V3**：已将前端相图缩放统一为等比 180×180，并在预设按钮与状态栏直接展示经 Python QR 验证的 λ₁、λ₂ 数值。

## 参考资料

- [Nusse, H. E. & Yorke, J. A. (1998) — Dynamics: Numerical Explorations (Tinkerbell Map), Springer](https://link.springer.com/book/10.1007/978-1-4612-0219-6)
- [Alligood, K. T., Sauer, T. D., & Yorke, J. A. (1996) — Chaos: An Introduction to Dynamical Systems, Springer](https://link.springer.com/book/10.1007/b97589)
- [Eckmann, J.-P. & Ruelle, D. (1985) — Ergodic theory of chaos and strange attractors, Reviews of Modern Physics 57:617](https://doi.org/10.1103/RevModPhys.57.617)
