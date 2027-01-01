# May-Leonard (1975) 三物种循环竞争异宿环动力学实验室

- **项目编号**：`may-leonard-3species-cyclic-dynamics-lab--gem98v4--p09`（批次 `20270101-gem-98v4` / 槽位 `P09`）
- **类别**：`A` — 数学几何与动力学可视化
- **入口文件**：`index.html`
- **独立评审人数**：1 名（只读子智能体独立审查）
- **当前阶段**：`V3`（已完成并复验）

## 简介与核心结果

交互式 May-Leonard 三物种循环竞争 ODE 动力学实验室，结合三维单纯形投影与时间序列，配套 Python RK4 验证脚本 verify_may_leonard.py，完整呈现 α+β<2 渐近稳定共存与 α+β>2 异宿环（Heteroclinic Cycle）指数减速振荡。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史 1,552 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**：组织 1 名独立只读子智能体逐行审查源码、边界条件与实验设计。
- **V3**：独立只读评审 #1（Reviewer A）运行 verify_may_leonard.py 复验对称不动点 1/(1+α+β)、稳定性相变阈值 α+β=2 与前端单纯形投影一致性（PASS）。

## 真实权威参照

- [R. M. May & W. J. Leonard (1975), Nonlinear Aspects of Competition Between Three Species, SIAM J. Appl. Math.](https://doi.org/10.1137/0129022)
- [J. Hofbauer & K. Sigmund (1998), Evolutionary Games and Population Dynamics](https://doi.org/10.1017/CBO9781139173179)
- [Wikipedia: May–Leonard model](https://en.wikipedia.org/wiki/Competitive_Lotka%E2%80%93Volterra_equations)
