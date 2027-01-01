# OpenPGP (RFC 9580) 二进制包头与 ASCII Armor 离线安全调试器

- **项目编号**：`openpgp-rfc9580-packet-header-sec-debugger--gem90m5--p08`（批次 `20270101-gem-90m5` · 槽位 `P08`）
- **分类**：C · 工程安全/开发运维实用工具
- **配额标签**：真实需求证据
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审 1 次）

## 简介

纯离线浏览器端 OpenPGP (RFC 9580) 数据包与 ASCII Armor 调试器，内置 CRC-24 完整性校验、新旧包头与分片长度（Partial Body Length）解析，自动识别 EFAIL 风险 Tag 9 SED、弱哈希 MD5/SHA-1、v3 公钥及废弃 DSA 算法。

## 真实需求证据

RFC 9580 (2024) 正式引入 OpenPGP v6 密钥与 SEIPD v2 (AEAD) 取代易受 EFAIL 攻击的旧包格式，安全工程师与开发者需要零上传的本地包结构核验工具。

## 迭代与独立评审修复（V0 → V3）

- **V0**：去重立项、收集 ≥3 个真实权威参照并确定验证指标。
- **V1**：实现完整程序/实验脚本并运行初始测试与基准采集。
- **V2**：完成 1 份独立评审核查。
- **V3**：根据独立评审为 4 字节大端长度计算添加无符号右移 `>>> 0` 防止 32 位符号溢出，并补全 RFC 9580 §4.2.2.4 Partial Body Length（224..254）多块分片循环拼接逻辑。

## 权威参照

- [IETF RFC 9580 — OpenPGP (July 2024)](https://datatracker.ietf.org/doc/html/rfc9580)
- [EFAIL: Breaking S/MIME and OpenPGP Email Encryption (USENIX Security 2018)](https://efail.de/)
- [Sequoia-PGP Packet Inspection Reference](https://sequoia-pgp.org/)
