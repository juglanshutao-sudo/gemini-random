# Webmin 离线安全配置审计器 (CVE-2026-156569 / CVE-2026-102337)

- **批次 / 槽位**：`20270101-g45f` / `P05`
- **分类**：`E`（探索研发：`False`，真实需求：`True`）
- **入口**：`src/cli.py`
- **状态**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

面向自托管 Webmin 实例的离线 Docker Compose、.env 与 miniserv.conf 安全审计工具，精准检测 CVE-2026-156569（CVSS 9.8 严重未认证 PAM root 会话绕过，修复版本 2.690）、CVE-2026-102337（SSRF，修复版本 2.652）、`pam_conv=1`+`pamany` 触发条件及特权容器/端口公网暴露，输出 JSON 与 SARIF 2.1.0。

## 核心机制与 V2 整改结论

V2 统一升级审计引擎支持 Compose 长语法 `ports:`、预发布版本比较（`2.690-rc1`）、`@sha256` 摘要格式校验且不屏蔽已知漏洞版本标签、严格产品镜像匹配（消除 `busybox` 误报）、`miniserv.conf` 键名大小写无关解析，并在 SARIF 中完整写入 `properties.cve` 与相对路径。

## 公开真实需求证据

- https://www.tuskira.ai/advisories/cve-2026-156569
- https://nvd.nist.gov/vuln/detail/CVE-2026-102337

## 真实参照项目与差距分析

- https://github.com/webmin/webmin
- https://github.com/aquasecurity/trivy
- https://github.com/bridgecrewio/checkov

**差距分析**：Trivy/Checkov 侧重通用镜像 CVE 库或通用 IaC 策略，通常不联动解析 `miniserv.conf` 中 `pam_conv=1` 与 `pamany` 的组合触发条件；本工具实现零依赖离线联合规则审计与 SARIF 2.1.0 输出。

## 独立对抗评审与验收

- **评审覆盖**：1 independent adversarial reviewer (R4 Security Auditor QA)
- **评审与整改摘要**：R4 发现共享引擎长语法 ports 丢失、预发布版本漏报、Finding.cve 为空导致 SARIF 无 CVE 字段、辅助镜像误报及 miniserv.conf 大小写敏感。V2 全部修复并通过对抗回归测试。
- **视觉验证状态**：`not_applicable_cli_tool`
- **自动化测试**：`python3 -m unittest discover -s tests` 全部通过。
