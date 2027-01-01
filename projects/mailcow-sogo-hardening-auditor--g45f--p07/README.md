# Mailcow & SOGo 离线安全配置审计器 (CVE-2026-160795 在野利用防护)

- **批次 / 槽位**：`20270101-g45f` / `P07`
- **分类**：`E`（探索研发：`False`，真实需求：`True`）
- **入口**：`src/cli.py`
- **状态**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

针对 2026 年 12 月 30 日披露且已在野利用的 SOGo 未认证任意文件读取漏洞 CVE-2026-160795（SOGo < 5.12.15，mailcow < 2026-12b）的离线配置审计器，联动检查 `mailcow.conf` 与 Compose 中的 `SKIP_SOGO`、SOGo 20000 端口公网暴露及 `DBPASS`/`DBROOT`/`API_KEY` 弱口令。

## 核心机制与 V2 整改结论

V2 改为两阶段解析（先聚合 `.env`、`mailcow.conf` 与所有 Compose `svc.env`，再执行规则判定），彻底修复 Compose 内 `SKIP_SOGO=y` 及弱密钥被忽略的 P0 缺陷，同时支持 `5.12.15-rc1` 预发布版本拦截、长语法端口与 SARIF CVE 元数据输出。

## 公开真实需求证据

- https://www.tuskira.ai/advisories/cve-2026-160795

## 真实参照项目与差距分析

- https://github.com/mailcow/mailcow-dockerized
- https://github.com/Alinto/sogo
- https://github.com/aquasecurity/trivy

**差距分析**：mailcow 使用日期+字母后缀（如 `2026-12a` vs `2026-12b`）而非标准 SemVer，且可通过 `SKIP_SOGO=y` 临时缓解；本工具专门编码了双版本体系与缓解开关联动逻辑。

## 独立对抗评审与验收

- **评审覆盖**：1 independent adversarial reviewer (R4 Security Auditor QA)
- **评审与整改摘要**：R4 发现 Compose `environment:` 中的 `SKIP_SOGO` 与凭据未合入 `env_map`（P0）、`5.12.15-rc1` 漏报（P0）及 SARIF 未填充 CVE。V2 全部整改并通过回归单测。
- **视觉验证状态**：`not_applicable_cli_tool`
- **自动化测试**：`python3 -m unittest discover -s tests` 全部通过。
