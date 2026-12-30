# BDF2 vs 隐式梯形法、RK4 与前向欧拉刚性 ODE 探索实验

- **项目编号**：`bdf2-vs-rk4-trapezoid-stiff-ode-lab--gem48t9--p13`（Batch 48 / `20261231-gem-48t9` / `P13`）
- **类别**：D. 探索性科学计算与算法假设检验
- **入口文件**：`experiment.py`
- **探索研发**：是 | **真实需求证据**：否 | **独立评审数**：3
- **官方实验结论**：`有条件成立`

## 项目简介

12 种子刚性/非刚性 ODE 积分器对照实验（N=50 步, h=0.04）：非刚性振荡下 RK4（-4.82）与梯形法（-2.11）显著优于 BDF2（-1.51）；强刚性 |hλ₁|∈[24,48] 下 RK4/前向欧拉 12/12 发散，L-稳定 BDF2（-3.80）显著抑制 A-稳定梯形法（-2.05）数值振铃。

## V0—V3 迭代与评审修复记录

- **V0**：检索历史 752 项作品目录确认零主题重叠，在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型与对应验证脚本/12 种子对照实验。
- **V2**：接受 3 名独立只读评审员审计。
- **V3**：采纳 3 名独立评审意见：在 12/12 发散基线上省略截断配对 t 统计避免常数上限假象、明确标注步成本差异并重绘清晰柱内标签，0/12 下界截断，官方结论：有条件成立。

## 真实权威参照

- [Hairer & Wanner, Solving Ordinary Differential Equations II: Stiff and Differential-Algebraic Problems](https://link.springer.com/book/10.1007/978-3-642-05221-7)
- [Curtiss & Hirschfelder, Integration of Stiff Equations (PNAS, 1952)](https://www.pnas.org/doi/10.1073/pnas.38.3.235)
- [LeVeque, Finite Difference Methods for Ordinary and Partial Differential Equations (SIAM)](https://epubs.siam.org/doi/book/10.1137/1.9780898717839)
