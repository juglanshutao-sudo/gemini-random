# ZITADEL 离线安全配置审计器 (CVE-2026-155597 / CVE-2026-155592)

- **批次 / 槽位**：`20270101-g45f` / `P06`
- **分类**：`E`（探索研发：`False`，真实需求：`True`）
- **入口**：`src/cli.py`
- **状态**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

面向自托管 ZITADEL 身份认证平台的离线安全配置审计器，覆盖 CVE-2026-155597（CVSS 9.6 跨组织服务用户 ID 碰撞，影响 4.15.2–4.20.7，修复版本 4.20.8/4.22.1）、CVE-2026-155592（项目 ID 碰撞，<4.22.1）、弱/默认 32 字节 Masterkey、TLS 禁用与 CockroachDB/PostgreSQL 公网暴露，支持 JSON/SARIF 2.1.0。

## 核心机制与 V2 整改结论

V2 修复 2 段版本号（如 `v4.21`）因可变标签分支跳过 CVE 检查的缺陷、支持长语法 `ports:` 与预发布 `-rc1` 判定、收敛镜像匹配范围避免无关镜像误报，并在 SARIF 规则属性中写入真实 CVE 编号与清晰标题。

## 公开真实需求证据

- https://brandefense.io/knowledge-hub/vulnerabilities/cve-2026-155597/

## 真实参照项目与差距分析

- https://github.com/zitadel/zitadel
- https://github.com/aquasecurity/trivy
- https://github.com/hadolint/hadolint

**差距分析**：通用容器扫描器难以识别 ZITADEL 专属环境变量 `ZITADEL_MASTERKEY` 默认占位字符串与 `ZITADEL_TLS_ENABLED=false` 组合风险；本工具将版本区间判定与关键密钥/数据库边界审计合二为一。

## 独立对抗评审与验收

- **评审覆盖**：1 independent adversarial reviewer (R4 Security Auditor QA)
- **评审与整改摘要**：R4 指出 2 段标签 `v4.21` 漏报 CVE-2026-155592、SARIF 缺少 `properties.cve` 及宽泛镜像匹配误报。V2 全部修复并验证 SARIF 与回归测试通过。
- **视觉验证状态**：`not_applicable_cli_tool`
- **自动化测试**：`python3 -m unittest discover -s tests` 全部通过。
