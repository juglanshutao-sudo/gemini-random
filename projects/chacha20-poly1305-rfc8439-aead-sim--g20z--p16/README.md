# RFC 8439 ChaCha20-Poly1305 认证加密 (AEAD) 纯 Python 参考实现与向量核验器

- **槽位 / 批次**: `P16` / `20261230-g20z`
- **分类**: `G` | **探索研发**: `否` | **真实需求**: `否`
- **入口**: `src/chacha20_poly1305.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

严格按 IETF RFC 8439 规范实现的纯 Python ChaCha20 流密码、Poly1305 一次性认证码与 AEAD 组合加密器，内置常时间标签比对、32 位块计数器溢出防护与官方标准测试向量套件。

## 核心机制

逐节对齐 RFC 8439 2.1.1（Quarter Round）、2.5.2（Poly1305）与 2.8.2（AEAD 完整加密认证向量），在块计数器超界或跨 2³²−1 回绕时主动抛出 OverflowError 防止密钥流重用。

## V2–V3 实测结果与验收结论

V2 单元测试全通：精确通过 RFC 8439 2.1.1 Quarter Round、2.5.2 Poly1305 与 2.8.2 AEAD 官方向量，验证空明文与 64B 对齐明文往返、ct/aad/tag 任意篡改与短标签拒绝，以及 32 位计数器溢出 OverflowError 防护。

## V2 独立对抗评审整改摘要

- 强制校验 32 位块计数器范围 [0, 2^32-1] 及多块溢出（抛出 OverflowError）并校验 tag 长度必须为 16 字节。
- 补齐 RFC 8439 2.1.1 / 2.5.2 组件测试向量、空明文/64B 对齐往返、AAD/Tag 篡改与计数器溢出单元测试。

## 参考项目与文献

- https://www.rfc-editor.org/info/rfc8439/
- https://cr.yp.to/chacha/chacha-20080120.pdf
- https://cr.yp.to/mac/poly1305-20050329.pdf
- https://cr.yp.to/chacha.html
