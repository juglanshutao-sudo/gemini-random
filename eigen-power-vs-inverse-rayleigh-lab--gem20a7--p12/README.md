# 探索研发：对称矩阵特征值求解 幂法 vs 位移逆迭代 vs Rayleigh 商迭代 (RQI) 谱间隙基准实验室

- **项目编号**：`eigen-power-vs-inverse-rayleigh-lab--gem20a7--p12`（Batch `20261230-gem-20a7` / `P12`）
- **类别**：`E` — 探索性算法与基准研究
- **入口文件**：`eigen_iter_lab.py`
- **当前状态**：`已完成`（`V3`）

## 简介

12 种子可控谱间隙（delta=0.25/0.05/0.005, N=120）实验对比缓存矩阵乘幂法、单次 LU 分解位移逆迭代与立方收敛 Rayleigh 商迭代（RQI）的迭代步数、挂钟耗时交叉点及冷启动吸引域行为。

## 探索研发结论

- **官方结论标签**：`成立`
- **独立评审数量**：3 名独立只读评审员完成 V2 审计并在 V3 复验
- **实验产物**：`results.json` 与 `benchmark_plot.png`（已视觉核验）

## 迭代记录（V0–V3）

- **V0**：完成历史 304 项目程序化零重叠查重并在 `lab/coordination` 登记立项。
- **V1**：完成核心功能实现、单元测试 / 数值验证脚本与首轮基准图表生成。
- **V2**：3 名独立评审发现 2 个关键公平性 MAJOR 缺陷：power_iteration 每步执行 3 次冗余 A@q、shifted_inverse_iteration 每步重复 O(N^3) 求解未复用 LU 分解，且缺少 IQR 统计与冷启动 RQI 吸引域量化。
- **V3**：V3 消除幂法冗余乘（每步 1 次 matvec）、逆迭代改为 scipy.linalg.lu_factor 单次分解复用、随机化执行顺序、补齐 raw_ms/IQR 与冷启动诊断（cold target λ₁=0/12 vs warm=12/12）并重跑 12 种子基准与视觉复核图表：聚合谱 RQI 仅 4 步（0.570ms）较幂法 2,836 步（36.240ms）快 63.6×，宽谱间隙幂法（0.444ms）反超 RQI（0.481ms），H1/H2/H3 全部通过，热启动前提下官方结论「成立」。

## 参考资料

- [Trefethen & Bau (1997) — Numerical Linear Algebra (Lecture 27: Rayleigh Quotient Iteration)](https://epubs.siam.org/doi/book/10.1137/1.9780898719574)
- [Golub & Van Loan — Matrix Computations (4th ed.)](https://jhupbooks.press.jhu.edu/title/matrix-computations)
- [Beresford N. Parlett (1998) — The Symmetric Eigenvalue Problem](https://epubs.siam.org/doi/book/10.1137/1.9781611971163)
