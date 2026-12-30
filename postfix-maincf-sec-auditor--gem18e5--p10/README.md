# Postfix main.cf 邮件网关开放中继与 TLS 安全审计器 CLI

- **项目 ID**：`postfix-maincf-sec-auditor--gem18e5--p10`
- **所属批次**：`20261230-gem-18e5`（槽位 `P10`）
- **类别**：`C` — DevSecOps 与工程安全审计
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`
- **真实需求证据**：自建 Postfix 邮件服务器一旦配置为开放中继（Open Relay）或启用已弃用 TLSv1.0/1.1 与 VRFY，将迅速被垃圾邮件黑名单封禁并触发数据泄露风险，离线配置审计具备直接运维价值。

## 项目简介

零依赖离线 Postfix main.cf 安全审计 CLI（规则 PFX-001 至 PFX-006），基于 ipaddress CIDR 解析检测开放中继、危险 mynetworks（含 IPv6 [::]/0）、TLS 降级、VRFY 枚举与宽松 HELO/Relay 限制。

## 使用与验证

运行 `python3 postfix_sec_audit.py --self-test` 执行自测，或 `python3 postfix_sec_audit.py <main.cf> --json` 审计 Postfix 配置。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 272 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-18e5。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #2（MAJOR）：V1 中 PFX-001 未识别 IPv6 [::]/0 且未用 ipaddress 做 CIDR 校验；PFX-002 未按令牌拆解且未检查 reject_unauth_destination 前是否存在 permit；PFX-003 误报合法安全级别 dane/verify；PFX-004 遗漏 >=TLSv1.0 与空 smtpd_tls_protocols。
- **V3**：引入 ipaddress 校验 IPv4/IPv6（含 [::]/0）、重写 PFX-002 令牌级 permit-before 顺序检测、在 PFX-003 白名单纳入 dane/verify、在 PFX-004 补齐 >=TLSv1.0 与空协议值告警；--self-test 全通过（bad=6, good=0）。

## 权威参照（≥3）

- [Postfix Official SMTPD Access & Relay Control README](https://www.postfix.org/SMTPD_ACCESS_README.html)
- [Postfix TLS Support & Security Levels (may / encrypt / dane / verify)](https://www.postfix.org/TLS_README.html)
- [RFC 7672 — SMTP Security via Opportunistic DANE TLS](https://datatracker.ietf.org/doc/html/rfc7672)
