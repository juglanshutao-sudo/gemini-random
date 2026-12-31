# Stalwart Mail Server config.toml 零依赖安全审计器

- **项目编号**：`stalwart-toml-mail-sec-auditor--gem64k7--p05`
- **所属批次**：`20261231-gem-64k7`（槽位 `P05`）
- **分类**：C · 真实需求安全审计、协议调试与工程工具
- **状态**：已完成（V3）
- **入口文件**：`audit_stalwart.py`

## 项目概述

基于 Python 标准库 tomllib 与 ipaddress 的 Stalwart Mail Server config.toml 静态安全审计器，覆盖 STW-001 至 STW-010 共 10 条安全规则，支持 JSON 输出与 CI 退出码。

## 真实需求证据

自托管邮件服务器 Stalwart Mail 在 GitHub Discussions 与自托管运维社区中频繁出现 fallback-admin 明文口令、开放中继（session.rcpt.relay = true）、公网明文管理/IMAP 暴露及关闭 DMARC/SPF 校验等高危配置误配，运维团队需要离线零依赖的 CI/CD 静态审计脚本。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 1,008 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 PASS_WITH_FIXES：指出子串匹配 "0.0.0.0" 会误报 10.0.0.0 且漏报 [::0]/:port；建议校验哈希最小长度、缺省 [tls] 块、auth.spf.verify.mail-from 与文件异常处理。
- **V3**：已改为 ipaddress.is_unspecified 精确解析主机地址（含 [::0]/:port 边界测试且不误报 10.0.0.0），补齐 STW-001 哈希长度>=20、STW-003 缺省 TLS 块、STW-007 mail-from 与 FileNotFoundError/TOMLDecodeError 捕获，--self-test 全通过（insecure=10/score=0, hardened=0/score=100）。

## 参考资料

- [Stalwart Labs — Stalwart Mail Server Official Documentation](https://stalw.art/docs/)
- [RFC 7489 — Domain-based Message Authentication, Reporting, and Conformance (DMARC)](https://datatracker.ietf.org/doc/html/rfc7489)
- [RFC 8314 — Cleartext Considered Obsolete: Use of TLS for Email Submission and Access](https://datatracker.ietf.org/doc/html/rfc8314)
