# Review & Remediation Log — P16 (checksum-crc32-adler32-fnv1a-collision-sim--g14t--p16)

- **Batch**: `20261230-g14t`
- **Review Coverage**: 1 independent reviewer (Interactive/Visual/AI/Systems)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `not_applicable_library_sim`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 将 `avalanche_score` 升级为支持可配置位宽 `out_bits`（修复 64 位 FNV-1a 按 32 位统计失真问题）。
- 为 CRC-32、CRC-32C 与 Adler-32 新增流式增量 `init` 参数，并补充突发位翻转检错率与 MurmurHash3 1/2/3 字节尾部覆盖测试。

## Post-Remediation Verification

全部 V2 校验和与哈希单测 PASS：CRC-32/Adler-32 与标准库 `zlib` 100% 比特一致，流式分块续算与整包计算一致，突发位错误检错率、MurmurHash3 尾部字节分支及 64 位雪崩评分（`out_bits=64`）全部验证通过。
