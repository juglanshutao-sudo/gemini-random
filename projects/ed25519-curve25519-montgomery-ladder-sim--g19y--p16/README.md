# RFC 7748 X25519 / Curve25519 蒙哥马利阶梯标量乘法与测试向量验证器

- **槽位 / 批次**: `P16` / `20261230-g19y`
- **分类**: `G` | **探索研发**: `否` | **真实需求**: `否`
- **入口**: `src/x25519_ladder.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

依据 RFC 7748 从零实现的 Curve25519 有限域 GF(2²⁵⁵−19) 算术、标准位钳制（clamping）、恒定控制流蒙哥马利阶梯（Montgomery Ladder）标量乘法与 X25519 密钥交换验证器。

## 核心机制

严格按 RFC 7748 §5 执行小端编解码、掩码位清除/置位及条件交换 cswap 蒙哥马利阶梯，并在 V2 中按 RFC 7748 §6.1 增加全零共享密钥（低阶点攻击）拒绝检查。

## V2–V3 实测结果与验收结论

V2 单元测试全部通过 RFC 7748 §5.2 官方测试向量（含 1000 次迭代向量）、Alice-Bob ECDH 交换一致性以及 §6.1 低阶点全零共享密钥拒绝检验。

## V2 独立对抗评审整改摘要

- 按 RFC 7748 §6.1 新增 `x25519_shared_secret` 全零输出检测，主动拒绝低阶贡献点。
- 补齐 32 字节长度校验与 RFC 7748 官方测试向量全量断言。

## 参考项目与文献

- https://www.rfc-editor.org/info/rfc7748/
- https://cr.yp.to/ecdh/curve25519-20060209.pdf
- https://research.tue.nl/p/en/publications/curve25519-new-diffie-hellman-speed-records/
- https://wstein.org/edu/124/misc/montgomery.pdf
