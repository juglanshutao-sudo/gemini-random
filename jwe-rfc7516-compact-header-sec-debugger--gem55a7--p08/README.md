# JWE (RFC 7516) 紧凑加密令牌头与算法安全离线调试器

- **项目 ID**：`jwe-rfc7516-compact-header-sec-debugger--gem55a7--p08`
- **批次号**：`20261231-gem-55a7`（槽位 `P08`）
- **分类**：C · 自托管配置与协议安全离线审计工具
- **入口文件**：`index.html`
- **状态**：已完成（V3，独立评审 1 份）

## 项目摘要

纯本地单页 HTML/JS JWE Compact Serialization（5 段）离线解析与安全审计器，检测 RSA1_5/none 弱算法、zip=DEF 压缩侧信道、dir/ECDH-ES 与密钥封装算法密钥段合法性、PBES2 迭代次数与盐值、epk 私钥字段泄漏以及 AES-GCM 与 AES-CBC-HMAC-SHA2 的 IV/AuthTag 长度。

## 真实需求证据

RFC 8725（JWT 最佳实践）与多起 JOSE/JWE 库漏洞（CVE-2023-50966、Bleichenbacher RSA1_5 预言机、PBES2 低迭代次数、zip=DEF 压缩侧信道与 epk 私钥误泄）表明开发者亟需零外传的本地 JWE 紧凑令牌审计工具。

## V0–V3 迭代记录

- **V0**：完成历史 864 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 1 名独立只读评审员代码与结果审查。
- **V3**：采纳独立评审员 B 意见：修正 RFC 7518 §4.6 规则（精确区分 ECDH-ES 必须空密钥段与 ECDH-ES+A*KW 必须非空密钥段）、补充 CBC-HS 的 16B IV 与 16/24/32B Tag 长度校验、强制 p2c 为整数并启用 fatal UTF-8 解码，Node VM 全场景复验通过。

## 权威参照（≥ 3 项）

- [IETF RFC 7516 — JSON Web Encryption (JWE)](https://datatracker.ietf.org/doc/html/rfc7516)
- [IETF RFC 7518 — JSON Web Algorithms (JWA)](https://datatracker.ietf.org/doc/html/rfc7518)
- [IETF RFC 8725 — JSON Web Token Best Current Practices](https://datatracker.ietf.org/doc/html/rfc8725)
