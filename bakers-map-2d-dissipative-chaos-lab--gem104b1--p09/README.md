# Baker's Map 广义面包师映射二维耗散混沌与 Lyapunov 实验室

- **项目 ID**：`bakers-map-2d-dissipative-chaos-lab--gem104b1--p09`
- **批次 / 槽位**：`20270102-gem-104b1` / `P09`
- **分类**：A · 交互几何与数学可视化
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：1

## 项目简介

可视化广义非对称分割（α=0.45）耗散面包师映射的康托分形吸引子、Lyapunov 指数谱与 Kaplan-Yorke 维数 D_KY；V3 修复前端水平方向 λ₁ 误累加 ln 2 的公式错配，严格对齐 α=0.45 的香农熵解析值 λ₁ = −α ln α − (1−α) ln(1−α) ≈ 0.68814。

## V0–V3 迭代与评审修复记录

- **V0**：完成全历史 1,648 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**：完成核心源码、自动化校验脚本与基准实验。
- **V2 独立评审**：独立评审 A（MAJOR_FIX）：指出迭代使用广义非对称分割 α=0.45/0.55，但 s1 硬编码累加 Math.log(2) 且副标题仍写 2xₙ (mod 1) 与 ln 2，与实际动力学不符。
- **V3 修复与复验**：按分支累加 Math.log(1/0.45) 与 Math.log(1/0.55)，解析参照改为 exactL1 = −0.45 ln 0.45 − 0.55 ln 0.55 ≈ 0.68814 并同步界面公式；Node 验证数值 λ₁=+0.68868 与解析值高度吻合。

## 权威参照（≥3）

- [Farmer, Ott & Yorke (1983) — The Dimension of Chaotic Attractors (Physica D)](https://doi.org/10.1016/0167-2789(83)90125-2)
- [Scholarpedia — Baker's Map & Kaplan-Yorke Dimension](https://en.wikipedia.org/wiki/Baker%27s_map)
- [Ott, E. (2002) — Chaos in Dynamical Systems (2nd Ed., Cambridge Univ. Press)](https://doi.org/10.1017/CBO9780511803260)
