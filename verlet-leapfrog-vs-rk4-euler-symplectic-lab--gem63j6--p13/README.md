# Velocity Verlet 辛积分 vs RK4 / Symplectic Euler / Explicit Euler 哈密顿长时能量守恒探索实验

- **项目 ID**：`verlet-leapfrog-vs-rk4-euler-symplectic-lab--gem63j6--p13`
- **所属批次**：`20261231-gem-63j6`（槽位 `P13`）
- **类别**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **独立评审人数**：3
- **官方实验结论**：`有条件成立`

## 项目简介

在非线性 Duffing 哈密顿振子 H(q,p)=0.5p²+0.5q²+0.125q⁴（T=400, 12 种子）上对比 4 种时间积分格式的最大相对能量漂移。粗步长 dt=0.30 下，2 阶辛格式 Velocity Verlet（3.46e-02）显著优于非辛 4 阶 RK4（1.36e-01, t=-6.8924, p<0.05）与 Symplectic Euler（3.82e-01, t=-10.1844）；细步长 dt=0.05 下 RK4（2.38e-05）凭借 O(dt⁴) 局部精度优于 Verlet（9.56e-04, t=+13.3724）；Explicit Euler 全部发散至 1e6 截断上限。官方结论：有条件成立。

## 实验可视化

![基准实验图表](./benchmark_plot.png)

## V0–V3 迭代与评审记录

- **V0**：完成历史 992 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证与首轮自检。
- **V2**：3 名独立评审员（A/B/C）全覆盖审核：评审员 A/C 评 APPROVE（逐比特复现 12 种子漂移与配对 t 检验，视觉确认 3 面板图表清晰）；评审员 B 评 REQUEST_CHANGES，建议将 verdict_note 中“持续耗散”改为更严谨的“非辛能量漂移随时间增长”，并显式披露 RK4 每步 4 次力计算（Verlet 仅 1 次）及 Explicit Euler 1e6 截断哨兵。
- **V3**：已按评审意见修订 verdict_note 措辞并在 results.json 写入 methodology_note，重跑实验复验通过。官方结论保持“有条件成立”。

## 参考资料

- [Hairer, E., Lubich, C., & Wanner, G. (2006) — Geometric Numerical Integration (2nd ed.), Springer](https://link.springer.com/book/10.1007/3-540-30666-8)
- [Verlet, L. (1967) — Computer 'Experiments' on Classical Fluids. I. Thermodynamical Properties of Lennard-Jones Molecules, Physical Review 159(1):98–103](https://journals.aps.org/pr/abstract/10.1103/PhysRev.159.98)
- [Yoshida, H. (1990) — Construction of higher order symplectic integrators, Physics Letters A 150(5–7):262–268](https://www.sciencedirect.com/science/article/abs/pii/0375960190900923)
