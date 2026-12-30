# 纯 Python SHA-256 / HMAC / HKDF (RFC 5869) 密码学原语验证套件

- **批次 / 槽位**: `20261230-g13s` / `P16`
- **类别 / 标签**: `G` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/crypto_primitives.py`
- **独立评审**: 1 独立评审 (Interactive/Visual/Systems)
- **视觉复验**: `not_applicable_library`

## 项目简介

不依赖底层 OpenSSL 的纯 Python 密码学教学与验证实现，严格按 FIPS 180-4、RFC 2104 与 RFC 5869 实现 SHA-256、HMAC-SHA256 与 HKDF-Extract/Expand，内置 64 轮状态追踪器（`sha256_trace`）与单比特翻转雪崩效应分析器。

## 核心机制

严格对照 NIST CAVP、RFC 4231（含超长块密钥 TC6）与 RFC 5869（含 TC1/TC2/TC3 长输入与零长度盐值）官方测试向量逐字节核验，提供 CLI 工具直接演示摘要计算、密钥派生与雪崩比特翻转率。

## V2–V3 实测结果与验收结论

全部 V2 密码学标准向量测试 PASS：与 Python `hashlib`/`hmac`、FIPS 180-4、RFC 4231（含 131 字节长密钥 TC6）及 RFC 5869 TC1/TC2/TC3 逐字节一致；`sha256_trace` 64 轮压缩追踪与 `avalanche_report` 单比特翻转汉明距离统计及 CLI 入口均验证通过。

## V2 独立对抗评审整改摘要

- 补齐 RFC 5869 Test Case 2（长输入 80 字节 IKM/salt/info -> 82 字节 OKM）与 RFC 4231 Test Case 6（超 64 字节密钥预哈希路径）官方向量验证。
- 新增 64 轮内部状态追踪函数 `sha256_trace`、单比特翻转雪崩分析 `avalanche_report` 及可直接运行的命令行演示入口。

## 参考项目与文献

- https://nvlpubs.nist.gov/nistpubs/fips/nist.fips.180-4.pdf
- https://www.rfc-editor.org/info/rfc2104/
- https://www.rfc-editor.org/info/rfc5869/
- https://csrc.nist.gov/projects/cryptographic-algorithm-validation-program/secure-hashing
- https://pycryptodome.readthedocs.io/en/v3.21.0/src/protocol/kdf.html
