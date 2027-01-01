# Lightdash .env 开源 BI 平台离线安全配置审计器

- **项目编号**：`lightdash-env-bi-sec-auditor--gem92p7--p06`
- **批次号**：`20270101-gem-92p7`（槽位 `P06`）
- **分类**：C — 工程安全审计与开发者工具
- **入口文件**：`lightdash_sec_auditor.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：1

## 项目概述与实测结果

零依赖离线 CLI 审计工具，覆盖 Lightdash .env 的 8 条核心规则（LD-001 至 LD-008），支持引号感知注释解析、${VAR} 密钥占位符豁免、缺失协议 SITE_URL 检出及完整 IPv4/IPv6 通配绑定识别。

## 真实需求证据

Lightdash 自托管社区长期存在默认 LIGHTDASH_SECRET="not very secret"、SECURE_COOKIES=false、明文 SITE_URL 及未配置 PGSSLMODE 等高频部署误配，需要离线零依赖审计器在上线前拦截高危项。

## V0–V3 迭代记录

- **V0**：完成主题去重立项、真实参照调研与核心设计规格冻结。
- **V1**：实现完整可运行源码、自测/求解器/多种子基准实验并产出初始图表与数据。
- **V2**：组织 1 名独立子智能体评审，逐行核查算法保真度、安全边界与实验严谨性。
- **V3**：根据独立评审（NEEDS_FIX）修复引号感知注释剥离、LD-001/LD-005 的 ${VAR} 占位符误报、LD-003 无协议 URL 漏报，并补齐 LD-006（*/::ffff:0.0.0.0）、LD-007（no）、LD-008（yes）边界值，回归自测 8/8 命中、安全配置 0 误报（score=100）。

## 真实权威参照

- [Lightdash Docs — Environment Variables & Self-Hosting Configuration](https://docs.lightdash.com/self-host/customize-deployment/environment-variables)
- [Lightdash Docs — Securing Lightdash with HTTPS & Secure Cookies](https://docs.lightdash.com/self-host/customize-deployment/use-an-external-database)
- [OWASP ASVS — Session Management & Secret Configuration](https://owasp.org/www-project-application-security-verification-standard/)
