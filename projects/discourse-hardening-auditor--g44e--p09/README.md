# Discourse 离线安全配置审计器 (CVE-2026-55674 / CVE-2026-53963)

- **批次与槽位**：`20270101-g44e` / `P09`（分类 `E`）
- **入口文件**：`src/cli.py`
- **阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **评审覆盖**：1 independent adversarial reviewer (R4 Security Auditor QA)
- **视觉检查状态**：`not_applicable_cli_tool`

## 项目概述

面向自托管 Discourse 部署的离线 Docker Compose、.env 与 app.yml 安全配置审计器，覆盖 CVE-2026-55674（CVSS 9.3 未授权 Cookie HTML 注入 / CSP 绕过，修复版本 2026.1.6/2026.5.2/2026.6.1/2026.7.0）与 CVE-2026-53963（CVSS 7.3 2FA 弹窗 XSS），输出 JSON 与 SARIF 2.1.0。

## 核心机制与 V2 整改亮点

V2 修复 Discourse `2026.0.x` 日历版本漏报（P1）、修复自定义镜像含 DB/Redis 子串被误跳过的应用镜像守卫漏洞（P0）、修复列表引号环境变量与 `@sha256:` 校验（P0），并补齐长语法 `ports:` 与 SARIF 2.1.0 完整元数据。

## 公开可核验需求证据

- https://www.strix.ai/cve/CVE-2026-55674
- https://safeguard.sh/resources/blog/cve-2026-53963-discourse-2fa-xss

## 实测结论与关键能力

- **覆盖 CVE 基线**：`CVE-2026-55674`（CVSS 9.3，未授权 Cookie HTML 注入 / CSP 绕过，修复于 `2026.1.6` / `2026.5.2` / `2026.6.1` / `2026.7.0`）、`CVE-2026-53963`（CVSS 7.3，2FA 对话框 XSS）。
- **配置基线**：`DISCOURSE_FORCE_HTTPS`、CSP 开关、`DISCOURSE_DEVELOPER_EMAILS`、容器 `privileged: true` 与数据库/Redis 公网暴露。
- **输出格式**：JSON 与 SARIF 2.1.0（含 `defaultConfiguration` 与 `partialFingerprints`）。

## 真实参照项目与差距分析

- **[Discourse Official Repository](https://github.com/discourse/discourse)**：采用 `YYYY.M.P` 日历版本发布并维护 `app.yml` 容器模板配置；本项目精准编码 2026.0–2026.7 安全基线。
- **[Aqua Trivy](https://github.com/aquasecurity/trivy)**：缺少针对 Discourse `app.yml` 中 `DISCOURSE_FORCE_HTTPS`、CSP 禁用与日历版本分支的离线专项规则。
- **[Bridgecrew Checkov](https://github.com/bridgecrewio/checkov)**：未覆盖 Discourse 2026.x 安全补丁线；本项目提供离线零依赖审计与 SARIF 2.1.0 报告。

## 快速运行与复验

```bash
# 运行自动化单元测试
python3 -m unittest discover -s tests -v
```
