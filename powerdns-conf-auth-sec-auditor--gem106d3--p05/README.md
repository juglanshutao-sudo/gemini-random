# PowerDNS Authoritative Server（pdns.conf）安全基线审计器

- **项目编号**：`powerdns-conf-auth-sec-auditor--gem106d3--p05`（Batch 106 / `20270102-gem-106d3` / `P05`）
- **类别**：`C` — 真实安全需求配置审计与协议调试工具
- **入口文件**：`audit_powerdns.py`
- **探索研发项目**：否（1 名独立评审）
- **真实需求证据**：是
- **当前状态**：`V3 已完成`

## 项目概述

针对真实权威 DNS 运维安全需求，离线审计 PowerDNS `pdns.conf` 的 10 项高危配置（AXFR 区域传送限制、API 密钥与监听暴露、Webserver 访问控制、特权降级 setuid/setgid、chroot 与版本指纹隐藏）。

## V0—V3 迭代记录

1. **V0**：完成全历史 1,680 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2（独立评审）**：独立评审 B（PASS_WITH_FIXES）指出：PowerDNS 无值布尔开关（如 `api=` 或裸键）在 `_is_truthy` 中存在边界解析遗漏。
4. **V3（修复与复验）**：修复 `_is_truthy` 布尔语义处理并补充回归断言，自测通过：insecure_findings=10 (score=0)，hardened_findings=0 (score=100)。

## 权威参照（≥3）

- [PowerDNS Authoritative Server Documentation — Security & Settings](https://doc.powerdns.com/authoritative/security.html)
- [PowerDNS Authoritative Settings Reference (allow-axfr-ips, webserver, api-key)](https://doc.powerdns.com/authoritative/settings.html)
- [NIST SP 800-81-2 — Secure Domain Name System (DNS) Deployment Guide](https://csrc.nist.gov/publications/detail/sp/800-81/2/final)
