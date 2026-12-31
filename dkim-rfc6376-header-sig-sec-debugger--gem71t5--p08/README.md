# P08 · DKIM (RFC 6376) 邮件签名头与 DNS 公钥策略离线审计器

- **项目 ID**：`dkim-rfc6376-header-sig-sec-debugger--gem71t5--p08`
- **所属批次**：`20261231-gem-71t5`（阶段 `V3 已完成`）
- **类别**：C · 真实需求安全配置审计、协议调试与工程工具
- **入口文件**：`index.html`
- **独立评审数**：1

## 项目简介

纯本地零外联 DKIM-Signature 头部与 DNS TXT 公钥策略审计器，检测 RFC 8301 弃用的 rsa-sha1、重复标签覆盖绕过、非数字/截断风险 l=、未覆盖 From/Subject/Date、过期 x=、Ed25519 密钥长度异常、算法与公钥类型双向失配、空吊销公钥与测试标志 t=y。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,120 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能、自测脚本或多基线实验实现与首轮验证。
- **V2**：独立评审员 B 评 PASS_WITH_FIXES：指出 DNS TXT 解析未检查重复标签 dups（存在重复 p= 绕过吊销检测风险）、缺少 Ed25519 公钥长度校验、缺少 rsa-* 对非 rsa 公钥的反向失配检查及 l= 非数字/畸形分段告警。
- **V3**：在 DNS TXT 解析中启用 dups 与 malformed 检查，新增 Ed25519 32B 长度校验、rsa-* 与 k= 反向失配检测及 l= 纯数字校验；Node VM 边界回归测试全通过。

## 权威参照

- [IETF RFC 6376 — DomainKeys Identified Mail (DKIM) Signatures](https://datatracker.ietf.org/doc/html/rfc6376)
- [IETF RFC 8301 — Cryptographic Algorithm and Key Usage Update to DKIM](https://datatracker.ietf.org/doc/html/rfc8301)
- [IETF RFC 8463 — A New Cryptographic Signature Method for DKIM (Ed25519-SHA256)](https://datatracker.ietf.org/doc/html/rfc8463)
