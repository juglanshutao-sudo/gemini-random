# Review & Remediation Log — P12 (ifs-barnsley-sierpinski-heighway-chaos-loom--g16v--p12)

- **Batch**: `20261230-g16v`
- **Review Coverage**: 1 independent adversarial reviewer (Interactive & Systems)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `blocked_by_sandbox_chromium_zygote`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 前端从 120k 次同步 fillRect 升级为 ImageData 直接像素写入 + rAF 节流，新增 Reseed 按钮与实时盒计数维数 HUD。
- 对齐前端与 Python 的 Sierpinski 权重（1/3）和高度（0.4330127），并在 Python 补充 n_points<=0 与空点集校验。

## Post-Remediation Verification

Python 单元测试 2/2 通过（Sierpinski 盒计数维数实测贴近 log(3)/log(2)≈1.585，种子确定性及非法输入校验通过），index.html 通过 node --check。
