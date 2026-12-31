# Oregonator Belousov-Zhabotinsky 化学振荡器刚性 ODE 交互实验室

- **项目编号**：`oregonator-bz-oscillator-chaos-lab--gem65m8--p09`
- **所属批次**：`20261231-gem-65m8`（槽位 `P09`）
- **类别**：A · 数学曲线、几何可视化与非线性动力系统交互工作室
- **入口文件**：`index.html`
- **独立评审数**：1

## 项目简介

Field-Körös-Noyes (1974) 三维 Oregonator BZ 化学振荡模型交互相空间与时间序列实验室，附带 Python 数值验证器（verify_oregonator.py），实时呈现化学计量因子 f 调控下的张弛振荡极限环振幅变化（f=0.8/1.0/1.4 对应 amp=0.87289/0.84504/0.78637）。

## 实测验证结果

f=0.8/1.0/1.4 极限环振幅分别为 0.87289 / 0.84504 / 0.78637；verify_oregonator.py 退出码 0。

## V0—V3 迭代记录

- **V0**：完成历史 1,024 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 A 评 PASS：核验 verify_oregonator.py 与前端积分器参数及极限环振幅（f=0.8/1.0/1.4: amp=0.87289/0.84504/0.78637）一致，非负浓度守恒与相图渲染稳定。
- **V3**：复跑 verify_oregonator.py 通过（OREGONATOR VERIFIER PASS），确认离线交互与数值验证闭环完成。

## 参考资料

- [Field, R. J. & Noyes, R. M. (1974) — Oscillations in chemical systems. IV. Limit cycle behavior in a model of a real chemical reaction, J. Chem. Phys. 60, 1877](https://doi.org/10.1063/1.1681288)
- [Strogatz, S. H. (2015) — Nonlinear Dynamics and Chaos, 2nd Ed., Westview Press](https://www.stevenstrogatz.com/books/nonlinear-dynamics-and-chaos-with-applications-to-physics-biology-chemistry-and-engineering)
- [Epstein, I. R. & Pojman, J. A. (1998) — An Introduction to Nonlinear Chemical Dynamics, Oxford University Press](https://global.oup.com/academic/product/an-introduction-to-nonlinear-chemical-dynamics-9780195096705)
