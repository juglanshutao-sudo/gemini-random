# Contao CMS 离线部署配置安全审计器 (CVE-2026-107848 / CVE-2026-107842)

- **批次 / 槽位**：`20270101-g42c` / `P07`
- **类别**：`C`（探索研发：`False`，真实需求：`True`）
- **入口**：`src/cli.py`
- **当前阶段**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

面向自托管 Contao CMS 的离线 Compose/.env 安全审计工具，核查 CVE-2026-107848（后台 CSRF）与 CVE-2026-107842（信息泄露）在 5.3 LTS（<5.3.50）与 5.7（<5.7.12）双分支的受影响版本，同时检测弱 APP_SECRET、APP_ENV=dev/APP_DEBUG=1 及数据库暴露。

## 核心机制与 V2 实测结果

V2 同步合入注释剥离、DB 服务优先判定、直接 CLI 启动与 SARIF 2.1.0 ruleIndex/region.startLine 补全，并通过含内联注释的多服务 MySQL/Postgres 回归测试复验。

## 快速运行与复验

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

## 参照项目与差距分析

- https://www.cve.org/CVERecord?id=CVE-2026-107848
- https://nvd.nist.gov/vuln/detail/CVE-2026-107842
- https://www.sentinelone.com/vulnerability-database/cve-2026-107848/

- 本作品针对上述参照项目的体量或通用抽象，实现了轻量级、零外部重依赖、可直接单命令复现与单测验证的独立教学/工程版本，并补齐了边界防护与对抗评审回归测试。

## 真实需求证据

- https://www.cve.org/CVERecord?id=CVE-2026-107848
- https://nvd.nist.gov/vuln/detail/CVE-2026-107842
- https://www.sentinelone.com/vulnerability-database/cve-2026-107848/
