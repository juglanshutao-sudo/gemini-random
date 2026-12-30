# Review & Remediation Log — P13 (hermite-kochanek-bartels-tcb-spline-studio--g18x--p13)

- **Batch**: `20261230-g18x`
- **Review Coverage**: 1 independent adversarial reviewer (Interactive/Systems Reviewer)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `blocked_by_sandbox_chromium_zygote`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 补齐控制点少于 2 个及 t 越界参数的边界防护。
- 强化进/出切向量可视化开关与控制点拖拽体验。

## Post-Remediation Verification

V2 单元测试与 `node --check web/app.js` 全部通过，验证 T=C=B=0 精确退化为 Catmull-Rom 样条且插值通过全部控制点。无头 Chromium 受沙盒 zygote 限制。
