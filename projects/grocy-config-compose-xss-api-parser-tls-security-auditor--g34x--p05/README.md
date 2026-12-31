# Grocy 离线配置与 Compose 安全审计器 (CVE-2026-71236 / XSS / API / TLS)

- **批次与槽位**：`20261231-g34x` / `P05`
- **分类**：`C`（真实需求实用工具）
- **当前阶段**：`V3`（已完成 V0–V3 迭代与独立对抗评审整改）
- **主入口**：`src/auditor.py`

## 项目概述
面向自托管家庭 ERP 系统 Grocy 的零依赖离线配置与 Docker Compose 防御性审计工具，覆盖 CVE-2026-71236 (GHSA-c924-wcfj-cr8j) 受影响版本识别、内联环境变量/PHP 配置解析、IPv6/公网端口暴露与 CSP/TLS 缺失检查，支持 SARIF 2.1.0 与 --fail-on CI 门禁。

## 核心机制与 V2 整改亮点
V2 补齐 Compose 内联 environment 映射与列表解析、预发布版 semver（-rc/-beta）精确比较、@sha256 摘要与带端口镜像仓库解析、YAML 注释剥离与 IPv6 [::] 绑定检测。

> **实测结论**：覆盖 CVE-2026-71236 精确版本区间（含 prerelease）、Compose 内联环境与 PHP 配置交叉审计、SARIF 2.1.0 规范输出及 --fail-on 退出码。

## 真实需求与漏洞证据
- https://github.com/advisories/ghsa-c924-wcfj-cr8j
- https://nvd.nist.gov/vuln/detail/CVE-2026-71236

## 参考项目与差距分析
- https://github.com/advisories/ghsa-c924-wcfj-cr8j
- https://nvd.nist.gov/vuln/detail/CVE-2026-71236
- https://github.com/grocy/grocy

**差距分析**：Grocy 官方文档与通用容器扫描器不会联立审计 config.php、.env 与 docker-compose.yml 中的业务开关、CSP 头与 CVE-2026-71236 缓解基线。本工具提供纯离线单命令基线核查与 SARIF 输出。

## 快速运行与测试
```bash
PYTHONPATH=. python3 -m unittest discover -s tests -v
```
