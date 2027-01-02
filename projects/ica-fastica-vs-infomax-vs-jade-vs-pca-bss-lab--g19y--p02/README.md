# 盲源分离独立成分分析 (ICA) 对比实验室 (FastICA Sym/Defl vs JADE vs Extended Infomax vs PCA)

- **槽位 / 批次**: `P02` / `20261230-g19y`
- **分类**: `E` | **探索研发**: `是` | **真实需求**: `否`
- **入口**: `src/run_benchmark.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `passed_real_png_visual_inspection`）

## 简介

在超 Gaussian（Laplace/Student-t）、亚 Gaussian（Uniform/Sawtooth/Sinusoid）与混合含噪（σ=0.08）三类盲源分离工况（N=1500, m=4, 10 种子）下，定量对比对称/紧缩 FastICA、四阶累积量联合对角化 JADE、Lee-Girolami-Sejnowski 扩展 Infomax 与 PCA 白化基线的 Amari 指数、SIR（dB）与单线程耗时。

## 核心机制

实现真实四阶累积量张量特征矩阵与 Givens 联合近似对角化（Cardoso JADE），以及带精确峰度切换判据和 Stiefel 流形切空间步长的 Extended Infomax，统一以 Amari 误差与置换不变 SIR 评估。

## V2–V3 实测结果与验收结论

10 种子实测：超 Gaussian 下 Extended Infomax（Amari=0.0157, SIR=31.49 dB, 4.51 ms）与 FastICA Sym（0.0158, 30.68 dB, 0.40 ms）领先；亚 Gaussian 下 JADE（0.0121, 33.60 dB, 0.54 ms）与 FastICA Sym（0.0125, 33.16 dB, 0.26 ms）表现最佳；混合含噪（σ=0.08）下 FastICA Sym（0.0192, 20.93 dB, 0.29 ms）与 Extended Infomax（0.0227, 20.74 dB, 5.49 ms）稳健优于 JADE（0.0401, 18.73 dB），而 PCA 仅做二阶去相关（Amari≈0.38–0.41, SIR≈2.3–3.3 dB）完全无法分离非 Gaussian 源。

## V2 独立对抗评审整改摘要

- 实现真实 Cardoso JADE 四阶累积量联合对角化，替换 V1 近似代理实现。
- 重写 Extended Infomax 为带精确峰度切换判据与 Stiefel 切空间更新及早停的稳定版本。
- 将 Panel C 耗时图升级为对数尺度横条图并经 view_file 实图复验，0.05 ms–4.51 ms 层次分明。

## 参考项目与文献

- https://www.cs.helsinki.fi/u/ahyvarin/papers/TNN99new.pdf
- https://pubmed.ncbi.nlm.nih.gov/10946390/
- https://papers.cnl.salk.edu/PDFs/An%20Information-Maximization%20Approach%20to%20Blind%20Separation%20and%20Blind%20Deconvolution%201995-3631.pdf
- https://direct.mit.edu/neco/article/10/2/251/6143/Natural-Gradient-Works-Efficiently-in-Learning
- https://scikit-learn.org/stable/modules/generated/sklearn.decomposition.FastICA.html
