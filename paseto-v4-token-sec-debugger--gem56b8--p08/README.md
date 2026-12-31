# PASETO v1–v4 令牌结构、尾部与声明安全离线调试器

- **项目 ID**：`paseto-v4-token-sec-debugger--gem56b8--p08`
- **批次号**：`20261231-gem-56b8`（槽位 `P08`）
- **分类**：C · 自托管配置与协议安全离线审计工具
- **入口文件**：`index.html`
- **状态**：已完成（V3，独立评审 1 份）

## 项目摘要

纯本地单页 HTML/JS PASETO v1–v4 令牌离线调试与安全审计器，严格校验版本/用途、无填充且规范尾比特的 Base64URL、v1/v2 弃用警告、v4/v3 签名与 local 最小字节数、未加密 Footer 敏感键泄漏以及严格 ISO-8601 exp/nbf 声明。

## 真实需求证据

PASETO 规范与现代无状态令牌审计实践表明，开发者常在未加密的 JSON Footer 中误放敏感字段、遗留旧版 v1/v2 协议、忽略 Base64URL 规范尾比特或未校验 exp/nbf 严格 ISO-8601 时间窗口。

## V0–V3 迭代记录

- **V0**：完成历史 880 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 1 名独立只读评审员代码与结果审查。
- **V3**：采纳独立评审员 B 意见：增加 RFC 4648 规范 Base64URL 零尾比特校验、将 Footer 敏感键检测改为大小写不敏感并扩充 api_key/privateKey/access_token、对 exp/nbf 启用严格 ISO-8601 字符串正则与 exp>nbf 顺序校验，Node VM 复验通过。

## 权威参照（≥ 3 项）

- [PASETO Specification — Platform-Agnostic Security Tokens (v1–v4)](https://github.com/paseto-standard/paseto-spec)
- [IETF RFC 4648 — The Base16, Base32, and Base64 Data Encodings](https://datatracker.ietf.org/doc/html/rfc4648)
- [PASERK Specification — Platform-Agnostic Serialized Keys](https://github.com/paseto-standard/paserk)
