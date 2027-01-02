# Review & Remediation Log — P04 (gp-acquisition-ei-vs-ucb-vs-pi-vs-thompson-lab--g18x--p04)

- **Batch**: `20261230-g18x`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 新增配对 Wilcoxon p 值表（vs Random）与 12 种子中位数/IQR 遗憾带，定量证实 PI 在多峰任务上的失效。
- 修正 Thompson 采样后验协方差 Cholesky 数值抖动并记录单步延迟（GP-UCB/EI/PI ~0.3–0.4 ms vs Thompson ~5.75 ms）。
- 完成 view_file 实图复验，曲线、阴影带与耗时柱状图清晰可读（注：Random 耗时 0.001 ms/step 在 2 位小数柱状标签上显示为 0.00 ms）。

## Post-Remediation Verification

12 种子实测：branin_clean 终值遗憾 PI（0.0215）< EI（0.0319）< Thompson（0.0374）< GP-UCB（0.0396）≪ Random（1.1326），全部 p=0.00024；branin_noisy 同样全员显著优于 Random（p=0.00024）。但 multimodal_2d 下发生显著分化：Thompson（0.1162, p=0.00464, 5.75 ms/step）、GP-UCB（0.1208, p=0.00024, 0.298 ms/step）与 EI（0.1983, p=0.00073, 0.395 ms/step）大幅领先，而 PI（1.3609, p=0.15063）因过度开发与 Random（1.9438）无统计显著差异。
