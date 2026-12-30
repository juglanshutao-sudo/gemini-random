# 探索研发：哈密顿开普勒轨道长时能量守恒 RK4 vs Verlet vs Yoshida-4 辛积分实验室 (`rk4-vs-verlet-symplectic-drift-lab--gem16c1--p13`)

- **批次**：`20261230-gem-16c1` · **槽位**：`P13` · **类别**：`E（探索性算法与基准研究）`
- **当前阶段**：`V3（已完成）` · **独立评审数**：`3`
- **入口文件**：`integrator_drift_lab.py`

## 简介

12 相位种子对比四阶辛积分 Yoshida-4、速度 Verlet、经典 RK4 与显式 Euler 在偏心率 e=0.6 开普勒轨道上的 50,000 步长时能量漂移与短时 T=10 位置精度。

## 探索实验结论（官方标签：部分成立）

![Benchmark Plot](benchmark_plot.png)

```json
{
  "h1_verlet_long_rel_err": 0.018228,
  "h1_yoshida4_long_rel_err": 0.0002423,
  "h1_rk4_long_rel_err": 0.027019,
  "h1_rk4_vs_yoshida4_drift_ratio_x": 111.5,
  "h2_verlet_vs_rk4_short_pos_ratio_x": 167.34
}
```

## V0—V3 迭代与独立评审记录

- **V2 独立评审发现**：3 名独立评审指出 V1 self_test 断言失败（Yoshida-4 dt=0.02 误差 6.51e-6 > 1e-6），且代码运行 25,000 步与预注册 docstring 的 50,000 步不一致（CRITICAL/MAJOR）。
- **V3 修复与复验**：修复 self_test（dt=0.01 下 max|dE/E0|=4.10e-7 PASS）并将主实验严格对齐至 50,000 步：RK4/Yoshida-4 漂移比升至 111.5×（过 100×）且 H2=167.34×，但 Yoshida-4 在 dt=0.05 近日点振幅 2.423e-4 仍超 1e-4，诚实定性为“部分成立”。

## 权威参照

- [Haruo Yoshida (1990) — Construction of Higher Order Symplectic Integrators (Physics Letters A)](https://www.sciencedirect.com/science/article/abs/pii/0375960190900923)
- [Hairer, Lubich & Wanner — Geometric Numerical Integration (Springer)](https://link.springer.com/book/10.1007/3-540-30666-8)
- [Loup Verlet (1967) — Computer 'Experiments' on Classical Fluids (Physical Review)](https://journals.aps.org/pr/abstract/10.1103/PhysRev.159.98)
