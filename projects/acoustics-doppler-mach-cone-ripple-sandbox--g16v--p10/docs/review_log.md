# Review & Remediation Log — P10 (acoustics-doppler-mach-cone-ripple-sandbox--g16v--p10)

- **Batch**: `20261230-g16v`
- **Review Coverage**: 1 independent adversarial reviewer (Interactive & Systems)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `blocked_by_sandbox_chromium_zygote`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 为 simulate_wavefronts 与 doppler_observed_frequency 补齐 c_sound>0、emit_rate>0、f_emit>=0、t_total>=0 严格校验，消除 emit_rate=0 除零崩溃。
- 修复前端 M=1.0 误标为 Subsonic（改为 Sonic (90°)）、修正波前发射累加器漂移，新增 Pause/Resume 按钮与窗口缩放边界钳制。

## Post-Remediation Verification

Python 单元测试 3/3 通过（含运动观察者、马赫角精度与非法参数 ValueError 校验），index.html 内联 JS 通过 node --check 语法校验。
