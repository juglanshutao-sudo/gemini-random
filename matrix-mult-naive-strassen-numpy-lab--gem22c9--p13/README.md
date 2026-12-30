# 探索研发：稠密矩阵乘法朴素 ikj vs 八路分治 vs Strassen 混合阈值在纯 Python 中的加速边界与误差放大实验室

- **项目 ID**：`matrix-mult-naive-strassen-numpy-lab--gem22c9--p13`
- **所属批次**：`20261230-gem-22c9`（槽位 `P13`）
- **分类**：E — 探索性算法与基准研究
- **定位与评审**：探索研发（3 名独立评审，官方结论：`部分成立`）
- **入口文件**：`matmul_strassen_lab.py`

## 项目简介

12 种子可复现实验在纯 CPython（N=16,32,64, cutoff=16）上对比缓存友好 ikj 朴素矩阵乘、标准八路分治与 Strassen 七乘分治的实测耗时边界及相对 BLAS 真值的浮点误差放大倍数。

## 运行与验证

运行 `python3 matmul_strassen_lab.py --self-test` 或 `python3 matmul_strassen_lab.py` 复现 12 种子基准与图表。

## V0–V3 迭代记录

- **V0**：完成历史 336 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-22c9。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：3 名独立评审确认 Strassen M1..M7 与 NumPy BLAS 精确吻合（误差 <1e-10），并确认诚实的「部分成立」结论：纯 Python N=64 下 Strassen（14.092 ms）因 18 次子矩阵加减列表分配开销，未快于八路分治（13.898 ms，0.986×，H1 未通过）亦未快于紧凑 ikj（12.295 ms，0.872×，H2 未通过），同时浮点最大绝对误差放大 3.01×（1.027e-12 vs 3.411e-13，H3 通过）。
- **V3**：保持经 3 名独立评审验证的 12 种子实测数据与可视化图表，诚实揭示 Strassen 在解释型 Python 中的内存分配常数壁垒与误差放大特性，官方结论维持「部分成立」。

## 权威参照

- [Volker Strassen (1969) — Gaussian Elimination is not Optimal (Numerische Mathematik 13)](https://link.springer.com/article/10.1007/BF02165411)
- [Nicholas J. Higham (1990) — Exploiting Fast Matrix Multiplication Within the Level 3 BLAS (ACM TOMS)](https://dl.acm.org/doi/10.1145/98267.98290)
- [Golub & Van Loan (2013) — Matrix Computations (Fast Matrix Multiplication)](https://www.press.jhu.edu/books/title/10678/matrix-computations)
