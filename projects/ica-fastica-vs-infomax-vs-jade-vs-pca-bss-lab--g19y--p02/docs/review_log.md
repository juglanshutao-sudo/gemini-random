# Review & Remediation Log — P02 (ica-fastica-vs-infomax-vs-jade-vs-pca-bss-lab--g19y--p02)

- **Batch**: `20261230-g19y`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Visual/Stats)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 实现真实 Cardoso JADE 四阶累积量联合对角化，替换 V1 近似代理实现。
- 重写 Extended Infomax 为带精确峰度切换判据与 Stiefel 切空间更新及早停的稳定版本。
- 将 Panel C 耗时图升级为对数尺度横条图并经 view_file 实图复验，0.05 ms–4.51 ms 层次分明。

## Post-Remediation Verification

10 种子实测：超 Gaussian 下 Extended Infomax（Amari=0.0157, SIR=31.49 dB, 4.51 ms）与 FastICA Sym（0.0158, 30.68 dB, 0.40 ms）领先；亚 Gaussian 下 JADE（0.0121, 33.60 dB, 0.54 ms）与 FastICA Sym（0.0125, 33.16 dB, 0.26 ms）表现最佳；混合含噪（σ=0.08）下 FastICA Sym（0.0192, 20.93 dB, 0.29 ms）与 Extended Infomax（0.0227, 20.74 dB, 5.49 ms）稳健优于 JADE（0.0401, 18.73 dB），而 PCA 仅做二阶去相关（Amari≈0.38–0.41, SIR≈2.3–3.3 dB）完全无法分离非 Gaussian 源。
