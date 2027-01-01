# Graylog 离线安全配置审计器 (CVE-2026-142307 / CVE-2026-55867)

- **批次 / 槽位**：`20270101-g45f` / `P08`
- **分类**：`E`（探索研发：`False`，真实需求：`True`）
- **入口**：`src/cli.py`
- **状态**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

面向自托管 Graylog 日志平台的离线安全配置审计器，检测 CVE-2026-142307（CVSS 7.1，<=7.2.3 Data Node 批量端点越权）、CVE-2026-55867（6.2.0–6.3.11，修复版本 6.3.12）、弱 `password_secret`、HTTP TLS 禁用及 MongoDB(27017)/OpenSearch(9200) 后端端口暴露。

## 核心机制与 V2 整改结论

V2 补全 `6.3.12-rc1` 预发布版本判定（R4 P0），将 `server.conf` 与环境变量键名统一小写化实现大小写无关审计，修复长语法端口与无关镜像误报，并在 SARIF 中完整携带 `CVE-2026-142307` / `CVE-2026-55867`。

## 公开真实需求证据

- https://app.opencve.io/cve/?vendor=graylog
- https://nvd.nist.gov/vuln/detail/CVE-2026-55867

## 真实参照项目与差距分析

- https://github.com/Graylog2/graylog2-server
- https://github.com/aquasecurity/trivy
- https://github.com/bridgecrewio/checkov

**差距分析**：Graylog 部署同时横跨 Docker Compose 环境变量与 `server.conf` 配置文件，且后端依赖 MongoDB/OpenSearch；本工具在离线状态下统一关联前后端端口暴露与多分支版本漏洞。

## 独立对抗评审与验收

- **评审覆盖**：1 independent adversarial reviewer (R4 Security Auditor QA)
- **评审与整改摘要**：R4 发现 CVE-2026-55867 遗漏 `6.3.12-rc1` 预发布检查（P0）、`server.conf` 大小写敏感及 SARIF CVE 字段缺失。V2 全部修复并验证通过。
- **视觉验证状态**：`not_applicable_cli_tool`
- **自动化测试**：`python3 -m unittest discover -s tests` 全部通过。
