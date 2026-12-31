# Odoo 离线安全配置审计器 (CVE-2026-130028 / CVE-2026-130029 / CVE-2026-25137)

- **批次与槽位**：`20270101-g44e` / `P06`（分类 `E`）
- **入口文件**：`src/cli.py`
- **阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **评审覆盖**：1 independent adversarial reviewer (R4 Security Auditor QA)
- **视觉检查状态**：`not_applicable_cli_tool`

## 项目概述

面向自托管 Odoo 部署的离线 Docker Compose、.env 与 odoo.conf 安全配置审计器，覆盖 CVE-2026-130028（<=16.0 SQL 注入，ODOO-SA-2026-11-23）、CVE-2026-130029、CVE-2026-25137（`list_db` 数据库管理页暴露）及 `admin_passwd`/特权容器检查，输出 JSON 与 SARIF 2.1.0。

## 核心机制与 V2 整改亮点

V2 修复当镜像名含数据库/缓存子串时误跳过 Odoo 主镜像检查的应用镜像守卫漏洞（P0）、修复列表型环境变量引号解析与 `@sha256:` 严格校验（P0），补齐 2 段版本（如 `odoo:16.0`）精确判定、长语法 `ports:` 与 SARIF 指纹字段。

## 公开可核验需求证据

- https://odotify.com/blog/odoo-security-advisory-november-2026/
- https://www.cve.org/CVERecord?id=CVE-2026-25137

## 实测结论与关键能力

- **覆盖 CVE 基线**：`CVE-2026-130028`（`<=16.0` SQL 注入，ODOO-SA-2026-11-23）、`CVE-2026-130029`、`CVE-2026-25137`（`list_db` 数据库管理器暴露）。
- **配置基线**：`odoo.conf` 中 `list_db`、`admin_passwd` 弱口令、`proxy_mode`、Docker `privileged: true` 与 PostgreSQL 端口暴露审计。
- **输出格式**：JSON 与 SARIF 2.1.0（含 `defaultConfiguration` 与 `partialFingerprints`）。

## 真实参照项目与差距分析

- **[Odoo Official Repository](https://github.com/odoo/odoo)**：定义 `odoo.conf` 安全开关（`list_db`、`admin_passwd`、`proxy_mode`）与 16.0/17.0/18.0 维护线。
- **[Aqua Trivy](https://github.com/aquasecurity/trivy)**：不深入审计 `odoo.conf` 中 `list_db = True` 与弱 `admin_passwd`；本项目提供专门的离线配置基线。
- **[Bridgecrew Checkov](https://github.com/bridgecrewio/checkov)**：缺乏 Odoo 专属 CVE-2026-130028 与数据库管理面暴露规则；本项目补齐零依赖 CLI 审计能力。

## 快速运行与复验

```bash
# 运行自动化单元测试
python3 -m unittest discover -s tests -v
```
