# Freivalds 随机矩阵乘法校验 vs 朴素/Strassen/行抽样探索评测

- **项目编号**：`freivalds-vs-naive-strassen-matmul-verify-lab--gem82e7--p15`
- **所属批次**：`20270101-gem-82e7`（槽位 `P15`，类别 `D`）
- **入口文件**：`experiment.py / results.json / benchmark_plot.png`
- **独立评审人数**：3
- **官方结论**：`部分成立`

## 简介

12 种子可复现 64×64 矩阵乘法单元素篡改检测对照实验，官方结论「部分成立」：Freivalds (k=10 轮，4.30ms) 检出率达 99.17%（119/120，远超随机 4 行抽样的 4.17%），但受限于 n=64 规模与 k=10 常数开销，相对朴素 O(n³) 校验（9.60ms）仅加速 2.2×（未达预设 5× 目标），Strassen（leaf=16）耗时 11.94ms。

## 迭代与独立评审复验（V0–V3）

- **V0**：完成立项登记、文献/需求对照与原型骨架搭建。
- **V1**：完成核心实现与首轮自动化测试/基准实验。
- **V2**：完成 3 名独立评审员代码与实验审查。
- **V3**：三名独立评审建议为 matmul_strassen 增加奇数维度安全回退守卫 → V3 已补充 (n % 2) != 0 回退至 matmul_naive 并重跑 12 种子全量实验，维持诚实结论「部分成立」。

## 参考资料

- [Freivalds (1977) — Probabilistic Machines Can Use Less Running Time (IFIP Congress)](https://en.wikipedia.org/wiki/Freivalds%27_algorithm)
- [Strassen (1969) — Gaussian Elimination is not Optimal (Numerische Mathematik 13)](https://link.springer.com/article/10.1007/BF02165411)
- [Mitzenmacher & Upfal — Probability and Computing: Randomized Algorithms](https://www.cambridge.org/core/books/probability-and-computing/1492F14C7823B729094300338277510C)
