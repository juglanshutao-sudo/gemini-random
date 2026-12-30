# Miniflux 自托管 RSS 阅读器 .env 生产安全配置审计器

- **项目编号**：`miniflux-env-rss-reader-sec-auditor--gem44p5--p05`（Batch `20261231-gem-44p5` / `P05`）
- **分类**：C — 安全审计与协议诊断工程工具（含真实需求证据）
- **入口文件**：`audit_miniflux.py`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

面向自托管 Miniflux 实例的零依赖 Python .env 离线安全审计 CLI，检测明文 BASE_URL、未启用 HTTPS/HSTS、弱数据库口令、通配 TRUSTED_REVERSE_PROXY_NETWORKS 与 SSRF/代理风险。

## 真实需求证据

自托管 Miniflux 运维人员常在反向代理部署中错误配置 TRUSTED_REVERSE_PROXY_NETWORKS（如 0.0.0.0/0）、HTTPS=0 或在 DATABASE_URL 中使用弱口令，引发 IP 伪造、明文会话与内网代理 SSRF 风险（参见 Miniflux 官方配置与安全文档）。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 688 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #2 发现加固 .env 解析器（支持行内 # 注释与配对引号）、改用 urlparse + IPv6 [::1] 环回校验封堵 localhost.evil.com 绕过、新增数据库口令字符熵检查及 ipaddress prefixlen<=1 通配网段识别（--self-test PASS: vuln=7, hardened=0）。

## 权威参考（≥3）

- [Miniflux Official Docs: Configuration Parameters](https://miniflux.app/docs/configuration.html)
- [Miniflux Official Docs: Reverse Proxy & TLS Hardening](https://miniflux.app/docs/howto.html)
- [OWASP Server-Side Request Forgery Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
