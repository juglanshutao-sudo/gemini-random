# Gogs 离线安全配置审计器 (CVE-2026-52799 私有附件越权下载防护)

- **批次 / 槽位**：`20270101-g45f` / `P09`
- **分类**：`E`（探索研发：`False`，真实需求：`True`）
- **入口**：`src/cli.py`
- **状态**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

面向自托管 Gogs Git 服务的离线安全配置审计器，检测 CVE-2026-52799（<0.14.3 在 `REQUIRE_SIGNIN_VIEW=false` 下未认证下载私有仓库附件）、弱 `SECRET_KEY`、数据库端口暴露与特权容器，输出 JSON 与 SARIF 2.1.0。

## 核心机制与 V2 整改结论

V2 新增分节感知 INI 解析器 `parse_ini_sections()`，仅对 `[service]` 下的 `REQUIRE_SIGNIN_VIEW` 与 `[security]` 下的 `SECRET_KEY` 触发规则，彻底消除其他 INI 分节同名键误报；同时支持 `0.14.3-rc1` 预发布拦截、长语法端口与 SARIF CVE 属性。

## 公开真实需求证据

- https://www.sentinelone.com/vulnerability-database/cve-2026-52799/

## 真实参照项目与差距分析

- https://github.com/gogs/gogs
- https://github.com/aquasecurity/trivy
- https://github.com/bridgecrewio/checkov

**差距分析**：现有通用扫描器往往仅比对镜像版本而忽略 `app.ini` `[service]` 分节中的 `REQUIRE_SIGNIN_VIEW` 开关；本工具精确校验 INI 作用域并与版本规则联动。

## 独立对抗评审与验收

- **评审覆盖**：1 independent adversarial reviewer (R4 Security Auditor QA)
- **评审与整改摘要**：R4 发现 `app.ini` 忽略 INI 分节导致跨节误报、`0.14.3-rc1` 漏报及 SARIF CVE 缺失。V2 引入分节解析并补齐对抗回归单测。
- **视觉验证状态**：`not_applicable_cli_tool`
- **自动化测试**：`python3 -m unittest discover -s tests` 全部通过。
