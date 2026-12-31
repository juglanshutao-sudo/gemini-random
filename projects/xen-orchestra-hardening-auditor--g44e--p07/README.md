# Xen Orchestra 离线安全配置审计器 (CVE-2026-133469 CISA KEV)

- **批次与槽位**：`20270101-g44e` / `P07`（分类 `E`）
- **入口文件**：`src/cli.py`
- **阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **评审覆盖**：1 independent adversarial reviewer (R4 Security Auditor QA)
- **视觉检查状态**：`not_applicable_cli_tool`

## 项目概述

面向自托管 Xen Orchestra（XO）部署的离线 Docker Compose、.env 与 config.toml 安全配置审计器，覆盖 CISA KEV 漏洞 CVE-2026-133469（空 JSON Cookie 认证绕过，修复版本 6.9.2 / 6.10.1）及 Redis/HTTP 明文/特权容器检查，输出 JSON 与 SARIF 2.1.0。

## 核心机制与 V2 整改亮点

V2 修复自定义 XO 镜像含 DB/Redis 子串被误跳过的应用镜像守卫漏洞（P0）、修复列表引号环境变量与 `@sha256:` 校验（P0），补齐 `-rc` 预发布标签与长语法 `ports:` 支持及 SARIF 2.1.0 完整指纹元数据。

## 公开可核验需求证据

- https://safeguard.sh/resources/blog/xen-orchestra-cve-2026-133469-empty-json-token-auth-bypass-kev

## 实测结论与关键能力

- **覆盖 CVE 基线**：`CVE-2026-133469`（CISA KEV，空 JSON Cookie 认证绕过，修复于 `6.9.2` 与 `6.10.1`）。
- **配置基线**：`config.toml` 明文 HTTP 暴露、Redis 未设密/公网绑定、Docker `privileged: true` 与镜像标签稳定性。
- **输出格式**：JSON 与 SARIF 2.1.0（含 `defaultConfiguration` 与 `partialFingerprints`）。

## 真实参照项目与差距分析

- **[Vates Xen Orchestra](https://github.com/vatesfr/xen-orchestra)**：官方 XO 仓库定义 6.9.x/6.10.x 分支与 `config.toml` HTTP/TLS/Redis 配置项。
- **[Aqua Trivy](https://github.com/aquasecurity/trivy)**：缺少针对 XO `config.toml` 监听接口与 CVE-2026-133469 分支版本线的离线配置联动审计。
- **[Bridgecrew Checkov](https://github.com/bridgecrewio/checkov)**：无虚拟化管理平面（XO）专属安全规则；本项目提供零依赖离线检查与 SARIF 输出。

## 快速运行与复验

```bash
# 运行自动化单元测试
python3 -m unittest discover -s tests -v
```
