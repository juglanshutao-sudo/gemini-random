# Review & Remediation Log — P16 (hamming-secdec-interleaving-ecc-sim--g15u--p16)

- **Batch**: `20261230-g15u`
- **Review Coverage**: 1 independent reviewer (Interactive & Systems)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `not_applicable_cli_tool`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 补齐 encode_hamming84/decode_hamming84 及交织编解码的严格边界校验（拦截 depth<=0、越界 nibble/codeword 与非 8*depth 整数倍截断比特流）。
- 在文档中明确 Hamming(8,4) 最小距离 d_min=4 的 3-bit 误纠理论边界，并新增 depth+1 突发双错检出与越界参数单测。

## Post-Remediation Verification

通过全部 16 种半字节穷举测试（0 错/全 8 种单错 100% 纠正/全 28 种双错 100% 检出）、depth=4 下 4-bit 突发零丢包恢复、5-bit 突发双错告警及非法参数越界拦截测试。
