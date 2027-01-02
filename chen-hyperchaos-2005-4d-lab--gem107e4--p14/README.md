# Li-Tang-Chen (2005) 四维超混沌陈氏系统双正李雅普诺夫谱实验室

- **项目 ID**：`chen-hyperchaos-2005-4d-lab--gem107e4--p14`
- **批次 / 槽位**：`20270102-gem-107e4` / `P14`
- **类别**：`A`（数学几何与动力学可视化）
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

Li-Tang-Chen (2005) 4D 超混沌系统的 RK4 实时投影交互可视化工作室，附带 `verify_chen_hyperchaos.py` Gram-Schmidt 双正李雅普诺夫指数核验器（r=0.2/0.3/0.4 实测 λ₁/λ₂=+0.614/+0.083、+0.504/+0.190、+0.652/+0.147）。

## 迭代记录（V0–V3）

- **V0**：完成全历史 1,696 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并通过初始单元测试/实验运行。
- **V2**：完成 1 名独立只读子智能体深度评审。
- **V3**：应用 Reviewer-B 建议：为 `verify_chen_hyperchaos.py` 的 Gram-Schmidt 正交化增加 `n1 <= 0`/`n2 <= 0` 除零保护；3 组超混沌参数复验双正指数均通过。

## 权威参照（References）

- [Li, Tang & Chen (2005): Generating hyperchaos via state feedback control (Int. J. Bifurcation and Chaos)](https://doi.org/10.1142/S0218127405013988)
- [Chen & Ueta (1999): Yet another chaotic attractor (IJBC)](https://doi.org/10.1142/S0218127499001024)
- [Wolf et al. (1985): Determining Lyapunov exponents from a time series (Physica D)](https://doi.org/10.1016/0167-2789(85)90011-9)
