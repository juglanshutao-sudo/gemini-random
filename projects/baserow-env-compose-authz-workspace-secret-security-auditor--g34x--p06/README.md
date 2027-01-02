# Baserow 离线配置与 Compose 鉴权/密钥安全审计器 (CVE-2026-113359)

- **批次与槽位**：`20261231-g34x` / `P06`
- **分类**：`C`（真实需求实用工具）
- **当前阶段**：`V3`（已完成 V0–V3 迭代与独立对抗评审整改）
- **主入口**：`src/auditor.py`

## 项目概述
面向开源无代码数据库 Baserow 的离线 .env 与 docker-compose.yml 安全审计器，针对 CVE-2026-113359 (GHSA-fm4f-3f67-2hgv) 核验 2.3.0 修复版本、PUBLIC_URL 域名伪造、弱 SECRET_KEY 与公开注册/工作区越权风险，支持 SARIF 2.1.0 与 CI 门禁。

## 核心机制与 V2 整改亮点
V2 修复 localhost.evil.com 子串绕过（改用 urllib.parse 精确主机名校验）、Compose 内联 environment 解析、高熵密钥误报过滤与预发布版本比较。

> **实测结论**：精确解析 Baserow 2.3.0 修复基线与 PUBLIC_URL 主机边界，零误报区分占位密钥与高熵真实密钥。

## 真实需求与漏洞证据
- https://github.com/advisories/GHSA-fm4f-3f67-2hgv
- https://nvd.nist.gov/vuln/detail/CVE-2026-113359

## 参考项目与差距分析
- https://github.com/advisories/GHSA-fm4f-3f67-2hgv
- https://nvd.nist.gov/vuln/detail/CVE-2026-113359
- https://github.com/baserow/baserow
- https://github.com/baserow/baserow/releases/tag/2.3.0

**差距分析**：Baserow 管理员常通过 .env 与 docker-compose 混合注入配置，通用 lint 工具无法识别 Baserow 专属安全变量与 CVE-2026-113359 版本基线。本项目填补离线部署前静态合规检查空白。

## 快速运行与测试
```bash
PYTHONPATH=. python3 -m unittest discover -s tests -v
```
