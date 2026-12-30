# P13 — 随机傅里叶特征（RFF）与 Nyström 核岭回归近似精度-耗时权衡探索实验室

- **项目 ID**：`random-fourier-nystrom-kernel-lab--gem33b2--p13`
- **所属批次**：`20261231-gem-33b2`
- **类别**：`D`（探索研发与对照基准实验室）
- **入口文件**：`experiment.py`
- **独立评审人数**：3
- **当前状态**：已完成（V3）

## 概述

在 12 组固定随机种子（3301..3312，n_train=900, m=80）下对比 Exact-KRR、RFF-m80、Nyström-Uniform-m80 与 Nyström-KMeans-m80：Nyström-KMeans 在平滑低秩（t=-2.9186, 8/12 胜）与高频粗糙（t=-5.6106, 12/12 胜）机制下均显著优于 RFF，但在高频机制下相对 Nyström-Uniform 的差异未达统计显著（t=-0.7935, 6/12 胜）且 K-Means 耗时高达 108.9ms vs 2.54ms，官方结论：部分成立。

## 探索实验官方结论

- **官方结论标签**：`部分成立`
- **随机种子**：`3301..3312`（12 种子固定配对 t 检验，df=11，临界值 `t_crit=2.201`）
- **产物**：`experiment.py`、`results.json`、`benchmark_plot.png`（已视觉检查）

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`experiment.py`）与自动化测试/数值基准验证。
- **V2**：3 名独立评审员（#1/#2/#3）均核验 RBF 核特征映射、SVD 伪逆稳定化及 12 种子配对检验，确认 c1=true、c2=true、c3=false 及「部分成立」结论客观准确，且指出 Nyström-Uniform 在精度-延迟帕累托前沿上更具实用优势。
- **V3**：在实验报告中明确呈现 Nyström-Uniform（2.54ms）与 Nyström-KMeans（108.88ms）的延迟-精度权衡，复验 --self-test 2/2 PASSED 及图表视觉检查通过。

## 权威参照

- [Rahimi, A. & Recht, B. (2007) — Random Features for Large-Scale Kernel Machines, NeurIPS](https://papers.nips.cc/paper/2007/hash/013a006f03dbc5392effeb8f18fda755-Abstract.html)
- [Williams, C. & Seeger, M. (2000) — Using the Nyström Method to Speed Up Kernel Machines, NeurIPS](https://papers.nips.cc/paper/2000/hash/19de10adbaa1b2ee13f77f679fa1483a-Abstract.html)
- [Yang, T. et al. (2012) — Nyström Method vs Random Fourier Features: A Theoretical and Empirical Comparison, NeurIPS](https://papers.nips.cc/paper/2012/hash/621bf66ddb7c962aa0d22ac97d69b793-Abstract.html)
