# Munmuangsaen-Srisuchinwong (2011) 分段线性极简 Jerk 混沌实验室

- **项目 ID**：`munmuangsaen-2011-jerk-chaos-lab--gem101y7--p14`
- **批次 / 槽位**：`20270102-gem-101y7` / `P14`
- **分类**：A · 数学几何与动力学可视化
- **入口文件**：`index.html`
- **独立评审人数**：1 名

## 项目简介

Munmuangsaen-Srisuchinwong (2011) 极简分段线性 Jerk 混沌方程 d³x/dt³ = −a·d²x/dt² − dx/dt + |x| − 1 交互三维相图与 Benettin 最大 Lyapunov 指数验证器（a=0.58/0.60/0.62 实测 λ1 = +0.05059 / +0.03217 / +0.05072）。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,600 项目零重叠核查、真实权威参照调研与规格冻结。
- **V1（核心实现与首轮验证）**：完成可运行源码、单元测试/数值核验或 12 种子对照实验。
- **V2（独立评审）**：完成 1 名独立只读评审，形成缺陷与改进清单。
- **V3（修复与复验）**：采纳独立评审意见，将 verify_munmuangsaen.py 积分步数提升至 45,000 并加入 Benettin 非有限态/零距离保护，使 a=0.60 稳定收敛至 +0.03217。

## 权威参照（≥3）

- [Munmuangsaen, B. & Srisuchinwong, B. (2011): Elementary Chaotic Jerk Flows with a Simple Absolute-Value Nonlinearity (Physics Letters A)](https://doi.org/10.1016/j.physleta.2011.02.043)
- [Sprott, J. C. (1997): Simplest Dissipative Chaotic Flow (Physics Letters A)](https://doi.org/10.1016/S0375-9601(97)00088-1)
- [Benettin, G. et al. (1980): Lyapunov Characteristic Exponents (Meccanica)](https://doi.org/10.1007/BF02128236)
