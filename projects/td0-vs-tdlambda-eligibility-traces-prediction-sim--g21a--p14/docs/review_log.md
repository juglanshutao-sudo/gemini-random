# Review & Remediation Log — P14 (td0-vs-tdlambda-eligibility-traces-prediction-sim--g21a--p14)

- **Batch**: `20261230-g21a`
- **Review Coverage**: 1 independent Systems/Interactive reviewer
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `not_applicable_cli_only`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 新增 0<=lam<=1、0<=gamma<=1、alpha>0 校验与 MC 折扣回报。
- 新增 offline=True 批更新与 run_td_lambda_on_episodes 精确等价测试。

## Post-Remediation Verification

离线 TD(1) 与离线每次访问 MC 在 γ=0.9 下误差 < 1e-12 精确等价，异常 λ=1.5 正确抛出 ValueError。
