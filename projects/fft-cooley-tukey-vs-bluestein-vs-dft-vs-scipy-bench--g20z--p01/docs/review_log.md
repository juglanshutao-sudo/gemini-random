# Review & Remediation Log — P01 (fft-cooley-tukey-vs-bluestein-vs-dft-vs-scipy-bench--g20z--p01)

- **Batch**: `20261230-g20z`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, R&D Math/Code, R&D Visual/Stats)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `passed_real_png_visual_inspection`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 在 Bluestein 与 Naive DFT 中引入整数模相约简 ((k*k) % (2*n) 与 (k*m) % n)，消除大 N 浮点相位精度损失。
- 补齐严格 1D 输入校验、零能量信号 Parseval 防护、精确 scipy.stats.t 95% CI，并将规模扩展至 N=8192（朴素 DFT 限至 2048）且记录 IQR 带。
- 将 Panel C 图例移至左上空白区并经 view_file 实图复验，曲线与图例零重叠。

## Post-Remediation Verification

单线程实测（reps=7）：2 的幂 N=2048 时 Naive DFT 耗时 228.18 ms（α=2.25±0.12），而 Cooley-Tukey 仅 0.184 ms（1,241× 加速；N=8192 仅 0.565 ms，α=0.52±0.11）、Bluestein 0.998 ms（N=8192 为 3.905 ms，α=0.64±0.13）、SciPy PocketFFT 0.018 ms（N=8192 为 0.051 ms）；素数长度 N=2053 时 Bluestein（1.824 ms，N=4099 为 3.733 ms，α=0.70±0.12）较 Naive DFT（212.03 ms，α=2.14±0.30）加速 116×。经模相约简后，全部实现在 N≤8192 与素数 N≤4099 上相对 L2 误差均在 2.89×10⁻¹⁶–1.05×10⁻¹⁵ 之间，Parseval 误差 ≤ 4.09×10⁻¹⁶。
