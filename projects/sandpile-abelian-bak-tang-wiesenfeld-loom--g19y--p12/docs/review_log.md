# Review & Remediation Log — P12 (sandpile-abelian-bak-tang-wiesenfeld-loom--g19y--p12)

- **Batch**: `20261230-g19y`
- **Review Coverage**: 1 independent adversarial reviewer (Interactive/Systems)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `blocked_by_sandbox_chromium_zygote`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 新增负沙粒校验（ValueError）与 max_steps 不收敛保护（RuntimeError）。
- 验证单位元 e 满足 relax(e + e) == e 与四重对称性。

## Post-Remediation Verification

V2 补齐负沙粒输入拒绝与最大松弛步数防死循环守卫，Python 核心单测通过阿贝尔交换律与沙堆群单位元对称性校验，前端 JS 通过 `node --check`。
