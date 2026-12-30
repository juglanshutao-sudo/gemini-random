# DANE TLSA (RFC 6698 / RFC 7671) 记录语义解析与安全调试器

- **项目编号**：`dane-tlsa-rfc6698-sec-debugger--gem32a9--p08`
- **所属批次**：`20261230-gem-32a9`（槽位 `P08`）
- **类别**：`C` — 安全配置审计与协议合规工程工具
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

纯前端零依赖 DANE TLSA 记录解析与安全合规调试器，严格校验 _port._proto.domain DNS 标签、Usage/Selector/Matching Type 规范整数、十六进制摘要长度（SHA-256 64 hex / SHA-512 128 hex）与 RFC 7671 3-1-1 最佳实践。

## 真实需求证据

SMTP/HTTPS 运维部署 DANE TLSA 记录时，Usage/Selector/Matching Type 编码混淆、SHA-256/SHA-512 摘要长度不匹配或非规范 Owner Name 极易导致邮件投递与证书校验中断。

## V0–V3 迭代与评审记录

- **V0**：完成零重叠立项核查、真实参照调研与 `lab/coordination` 登记。
- **V1**：完成核心源码实现与真实测试/基准验证。
- **V2 独立评审**：独立评审员 #1 确认 DOM XSS 防护有效，但检出 MAJOR 问题：Number() 允许 0x3/1.0/1e0 等非规范整数通过，且 DNS 标签校验过宽、最佳实践告警在有错误时被抑制。
- **V3 修复复验**：V3 改用严格正则 /^[0-3]$/、/^[01]$/、/^[0-2]$/ 解析字段，补强 DNS 标签正则校验并解耦最佳实践告警输出，复验 Node vm.Script 通过。

## 权威参照

- [RFC 6698 — The DNS-Based Authentication of Named Entities (DANE) TLS Protocol: TLSA](https://datatracker.ietf.org/doc/html/rfc6698)
- [RFC 7671 — The DNS-Based Authentication of Named Entities (DANE) Protocol: Updates and Operational Guidance](https://datatracker.ietf.org/doc/html/rfc7671)
- [RFC 7672 — SMTP Security via Opportunistic DANE TLS](https://datatracker.ietf.org/doc/html/rfc7672)
