# 超定线性系统行作用与共轭梯度求解器（RK/CK/Block/CGLS）12 种子对照实验室

- **项目编号**：`kaczmarz-randomized-cyclic-cg-tomo-lab--gem40j7--p13`
- **批次 / 槽位**：`20261231-gem-40j7` / `P13`
- **类别**：`D`（探索研发与对照基准实验室）
- **入口文件**：`experiment.py`
- **独立评审人次**：3
- **官方结论**：`已否证`

## 项目简介

在 240×40 相干角排序与各向同性超定线性系统（12 种子 4001..4012, 15 轮行触达预算）上对比 Randomized Kaczmarz、Cyclic Kaczmarz、Block Kaczmarz(b=8) 与 CGLS(7 轮)。相干系统上 RK（2.36e-3）显著优于等矩阵访问 FLOPs 的 CGLS（2.77e-1, t=-19.97），但对 Cyclic Kaczmarz（2.71e-3, t=-0.81）未达显著性且在 12/12 种子上显著落后于 Block Kaczmarz（9.35e-7, t=+6.99）。诚实记录官方结论：已否证。

## 迭代记录（V0—V3）

- **V0**：完成零重叠核查与 `lab/coordination` 登记。
- **V1**：完成核心实现与自动化测试/基准实验。
- **V2**：完成 3 名独立只读评审员深度审查。
- **V3**：V2 独立评审指出 slug 含 cg 却未实现 CGLS、线性纵轴压扁数量级差异与各向同性机器精度噪声；V3 补齐标准 CGLS 求解器、增加零范数守卫与 1e-12 死区，并将双子图升级为 log10 纵轴与科学计数法标注，全量复验与视觉复核通过。

## 权威参照

- [Strohmer, T. & Vershynin, R. (2009) — A Randomized Kaczmarz Algorithm with Exponential Convergence, J. Fourier Anal. Appl.](https://link.springer.com/article/10.1007/s00041-008-9030-4)
- [Needell, D. & Tropp, J. A. (2014) — Paved with Good Intentions: Analysis of a Randomized Block Kaczmarz Method, Linear Algebra Appl.](https://www.sciencedirect.com/science/article/pii/S0024379512008336)
- [Björck, Å. (1996) — Numerical Methods for Least Squares Problems (CGLS), SIAM](https://epubs.siam.org/doi/book/10.1137/1.9781611971484)
