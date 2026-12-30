# 含噪低秩矩阵恢复（RandSVD q=2/q=0 / 子空间迭代 / Exact-SVD）12 种子对照实验室

- **项目 ID**：`randomized-svd-power-lanczos-lowrank-lab--gem38g5--p12`
- **所属批次**：`20261231-gem-38g5`（槽位 `P12`，类别 `D` — 探索研发与对照基准实验室）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`experiment.py`
- **独立评审**：3 名独立只读评审员

## 项目简介
在 12 种子 180×140 秩 6 含噪矩阵（信号奇异值高于 Marchenko-Pastur 噪声阈值）上对照 4 种低秩恢复算法。带 2 次幂迭代的 RandSVD-q2 相对恢复误差 0.31799，显著优于 RandSVD-q0（0.64985, t=-35.333）与 SubspaceIter-3（0.35787, t=-5.564），与 Exact-SVD（0.31569）仅差 0.00230，同时耗时仅 0.473 ms（较 Exact-SVD 7.170 ms 提速约 15 倍, t=-8.824）。官方结论：成立。

## 探索实验结论
- **官方结论标签**：`成立`
- **独立评审人次**：3 名独立只读评审员
- **实验产物**：`experiment.py`、`results.json`、`benchmark_plot.png`

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 3 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：3 名独立评审全票 PASS：确认双半步 QR 重正交实现严谨、15× 加速与 0.0023 误差差距完全可复现，并明确说明本实验对比对象为 RandSVD(q=0/2)、子空间迭代与 Exact-SVD。

## 权威参照
- [Halko, N., Martinsson, P. G. & Tropp, J. A. (2011) — Finding Structure with Randomness, SIAM Review 53(2)](https://epubs.siam.org/doi/10.1137/090771806)
- [Golub, G. H. & Van Loan, C. F. (2013) — Matrix Computations (4th Ed.)](https://www.press.jhu.edu/books/title/10678/matrix-computations)
- [Gavish, M. & Donoho, D. L. (2014) — The Optimal Hard Threshold for Singular Values is 4/√3](https://arxiv.org/abs/1305.5870)
