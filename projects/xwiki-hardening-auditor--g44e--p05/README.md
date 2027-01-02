# XWiki 离线安全配置审计器 (CVE-2026-154961 / CVE-2026-160938 / CVE-2026-160912)

- **批次与槽位**：`20270101-g44e` / `P05`（分类 `E`）
- **入口文件**：`src/cli.py`
- **阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **评审覆盖**：1 independent adversarial reviewer (R4 Security Auditor QA)
- **视觉检查状态**：`not_applicable_cli_tool`

## 项目概述

面向自托管 XWiki 实例的离线 Docker Compose、.env 与 xwiki.cfg/xwiki.properties 安全配置审计工具，覆盖 CVE-2026-154961（CVSS 9.3，修复版本 16.10.18/17.10.9/18.4.0）、CVE-2026-160938（OIDC <2.26.0，CVSS 9.3）及特权容器/弱凭证/端口公网暴露检查，输出 JSON 与 SARIF 2.1.0。

## 核心机制与 V2 整改亮点

V2 修复 compose 列表型环境变量整体加引号（`- "KEY=VAL"`）丢弃缺陷（P0）、修复 `@sha256:` 摘要格式严格校验（P0）、支持 2 段版本号与 `-rc` 预发布标签比较、支持 Tab 缩进与长语法 `ports:` 解析，并补全 SARIF `defaultConfiguration` 与 `partialFingerprints`。

## 公开可核验需求证据

- https://www.tuskira.ai/advisories/cve-2026-154961
- https://brandefense.io/knowledge-hub/vulnerabilities/cve-2026-160938/
- https://nvd.nist.gov/vuln/detail/CVE-2026-160912

## 实测结论与关键能力

- **覆盖 CVE 基线**：`CVE-2026-154961`（CVSS 9.3，修复于 `16.10.18` / `17.10.9` / `18.4.0`）、`CVE-2026-160938`（OIDC Authenticator `<2.26.0`，CVSS 9.3）、`CVE-2026-160912`。
- **配置基线**：`xwiki.superadminpassword` 弱口令/启用检查、容器 `privileged: true` 检测、数据库/Solr 端口公网绑定（含长语法 `ports:`）、镜像不可变摘要与 `-rc` 预发布标签精确判定。
- **输出格式**：结构化 JSON 与符合 GitHub Code Scanning 规范的 SARIF 2.1.0（含 `defaultConfiguration` 与 `partialFingerprints`）。

## 真实参照项目与差距分析

- **[XWiki Platform](https://github.com/xwiki/xwiki-platform)**：官方源码与发行说明定义了 16.10.x/17.10.x/18.x LTS 与安全补丁线；本项目将其固化为离线静态规则。
- **[Aqua Trivy](https://github.com/aquasecurity/trivy)**：通用镜像与 IaC 扫描器，不解析 XWiki 专属 `xwiki.cfg` / OIDC 扩展版本与超管配置；本项目补齐应用层深度基线。
- **[Bridgecrew Checkov](https://github.com/bridgecrewio/checkov)**：偏重云原生 Terraform/K8s；本项目针对单机/中小团队 Docker Compose 离线审计提供零依赖 CLI 与 SARIF 2.1.0。

## 快速运行与复验

```bash
# 运行自动化单元测试
python3 -m unittest discover -s tests -v
```
