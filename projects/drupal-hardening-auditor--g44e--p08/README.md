# Drupal 离线安全配置审计器 (CVE-2026-154269 / CVE-2026-132165 / CVE-2026-136716)

- **批次与槽位**：`20270101-g44e` / `P08`（分类 `E`）
- **入口文件**：`src/cli.py`
- **阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **评审覆盖**：1 independent adversarial reviewer (R4 Security Auditor QA)
- **视觉检查状态**：`not_applicable_cli_tool`

## 项目概述

面向自托管 Drupal 部署的离线 Docker Compose、.env 与 settings.php 安全配置审计器，覆盖 CISA KEV 漏洞 CVE-2026-154269（SA-CORE-2026-020 JSON:API 信息泄露，修复版本 10.6.24/11.4.15/11.5.1/12.0.1）及 CVE-2026-132165 / CVE-2026-136716（install.php），输出 JSON 与 SARIF 2.1.0。

## 核心机制与 V2 整改亮点

V2 修复 Drupal 镜像含 DB 子串被误跳过的应用镜像守卫漏洞（P0）、修复列表引号环境变量与 `@sha256:` 校验（P0），补齐 `trusted_host_patterns`/`update_free_access`/`install.php` 配置审计、`-rc` 预发布判定与 SARIF 2.1.0 指纹字段。

## 公开可核验需求证据

- https://www.drupal.org/security/core
- https://topscan.me/blog/cve-2026-154269-drupal
- https://www.stingrai.io/blog/drupal-cve-2026-154269-jsonapi-exploited-check-fix

## 实测结论与关键能力

- **覆盖 CVE 基线**：`CVE-2026-154269`（SA-CORE-2026-020 / CISA KEV JSON:API 泄露，修复于 `10.6.24` / `11.4.15` / `11.5.1` / `12.0.1`）、`CVE-2026-132165` 与 `CVE-2026-136716`（`install.php` CISA KEV）。
- **配置基线**：`settings.php` 中 `update_free_access`、缺失 `trusted_host_patterns`、弱 `hash_salt`、容器 `privileged: true` 与数据库公网暴露。
- **输出格式**：JSON 与 SARIF 2.1.0（含 `defaultConfiguration` 与 `partialFingerprints`）。

## 真实参照项目与差距分析

- **[Drupal Core](https://github.com/drupal/drupal)**：官方维护 10.6.x / 11.4.x / 11.5.x / 12.0.x 安全分支并定义 `settings.php` 加固参数。
- **[Aqua Trivy](https://github.com/aquasecurity/trivy)**：不解析 PHP `settings.php` 中 `update_free_access`、`trusted_host_patterns` 与 `install.php` 暴露；本项目补齐应用配置层审计。
- **[Bridgecrew Checkov](https://github.com/bridgecrewio/checkov)**：无 Drupal Core SA-CORE-2026-020 专项版本基线；本项目实现离线零依赖一键检查。

## 快速运行与复验

```bash
# 运行自动化单元测试
python3 -m unittest discover -s tests -v
```
