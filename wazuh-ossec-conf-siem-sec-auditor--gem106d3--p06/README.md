# Wazuh SIEM（ossec.conf）XML 安全配置审计器

- **项目编号**：`wazuh-ossec-conf-siem-sec-auditor--gem106d3--p06`（Batch 106 / `20270102-gem-106d3` / `P06`）
- **类别**：`C` — 真实安全需求配置审计与协议调试工具
- **入口文件**：`audit_wazuh.py`
- **探索研发项目**：否（1 名独立评审）
- **真实需求证据**：是
- **当前状态**：`V3 已完成`

## 项目概述

面向真实 SOC/SIEM 运维加固需求，离线解析 Wazuh Manager `ossec.conf` XML，检测 12 项关键安全风险（明文 syslog/UDP 远程采集、authd 密码与 TLS 证书校验缺失、Cluster 明文密钥、Vulnerability Detector 与 FIM 实时监控关闭等）并捕获畸形 XML。

## V0—V3 迭代记录

1. **V0**：完成全历史 1,680 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2（独立评审）**：独立评审 B（PASS_WITH_FIXES）指出：`<remote>` 节点省略 `<protocol>` 标签时 Wazuh 默认回退为 UDP，原检测仅匹配显式 `udp` 会漏报默认不安全配置。
4. **V3（修复与复验）**：将协议判定升级为 `proto in ("udp", "")` 覆盖默认回退场景，复跑自测通过：insecure_findings=12 (score=0)，hardened_score=100，malformed_caught=True。

## 权威参照（≥3）

- [Wazuh Documentation — ossec.conf Reference](https://documentation.wazuh.com/current/user-manual/reference/ossec-conf/index.html)
- [Wazuh Security Hardening — Securing Agent Enrollment (authd)](https://documentation.wazuh.com/current/user-manual/agent/agent-enrollment/security-options/index.html)
- [CIS Controls v8 — Audit Log Management (Control 8)](https://www.cisecurity.org/controls/v8)
