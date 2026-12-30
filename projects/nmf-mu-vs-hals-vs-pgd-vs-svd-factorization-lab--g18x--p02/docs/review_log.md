# Review & Remediation Log — P02 (nmf-mu-vs-hals-vs-pgd-vs-svd-factorization-lab--g18x--p02)

- **Batch**: `20261230-g18x`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 引入 HALS (NNDSVDa) 与真实 W 稀疏度基准线，验证确定性初始化在病态谱上的关键增益。
- 统一 8 种子共享随机初值与单线程耗时统计（中位数 + IQR），消除不同初始化带来的方差混淆。
- 重构误差与 Hoyer 稀疏度图表完成 view_file 实图复验，标签清晰无重叠。

## Post-Remediation Verification

8 种子实测：sparse_parts（真实 W 稀疏度 0.706）下 HALS（err=0.0106, sp=0.701, 8.04 ms）与 NeNMF-PGD（err=0.0106, sp=0.701, 10.96 ms）逼近 SVD 下界（0.0106）且远比 SVD（sp=0.402）稀疏；dense_noisy 下 MU 退化（0.0484）而 HALS（0.0218）/NeNMF-PGD（0.0214）紧贴 SVD（0.0186）；ill_conditioned 下 HALS (NNDSVDa) 以 0.0048 较随机初始化 HALS（0.0100）降误差 2.1×、较 NeNMF-PGD（0.0164）降 3.4×、较 MU（0.0302）降 6.3×。
