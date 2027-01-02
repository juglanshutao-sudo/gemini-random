# Review & Remediation Log — P02 (topic-model-lda-gibbs-vs-nmf-vs-lsa-coherence-lab--g21a--p02)

- **Batch**: `20261230-g21a`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Visual/Stats)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 消除 LDA 先知超参泄漏，增加 burn_in=25 后验采样平均与 searchsorted 采样。
- 修复 LSA SVD 符号翻转导致负权重主题被整流归零的缺陷。
- 改为 130/50 留出集 NPMI 评估与 12 种子 IQR 误差棒，Panel C 改为对数水平点图经 view_file 复验。

## Post-Remediation Verification

12 种子留出集评估（LDA 使用固定先验 α=0.25, β=0.12）：sparse_sharp 下 LDA（cos=0.998, NPMI=0.302, 2390.08 ms）与 KL-NMF（0.997, 0.302, 5.81 ms）持平而 NMF 快约 411×；moderate_mix 下两者均达 cos=0.992 / NPMI=0.172（NMF 5.84 ms vs LDA 2405.59 ms）；high_overlap 下 NMF（0.968）略优于 LDA（0.938）。符号对齐后 LSA 恢复率跃升至 0.769–0.846（1.54–2.08 ms）。
