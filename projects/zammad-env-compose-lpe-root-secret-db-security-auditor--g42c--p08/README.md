# Zammad 离线部署配置安全审计器 (CVE-2026-102489 / CVE-2026-102490)

- **批次 / 槽位**：`20270101-g42c` / `P08`
- **类别**：`C`（探索研发：`False`，真实需求：`True`）
- **入口**：`src/cli.py`
- **当前阶段**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

面向自托管 Zammad 工单系统的离线安全配置审计器，针对 CVE-2026-102489 与 CVE-2026-102490 分层核查版本（<6.5.5 CRITICAL、6.5.5 EOL 提示、7.0.0–7.1.2 HIGH 升级至 >=7.2.0），并审计 root/privileged 容器运行、弱 SECRET_KEY_BASE 与 Postgres/Redis 暴露。

## 核心机制与 V2 实测结果

V2 修复了 R4 指出的三大 P0 缺陷：行内注释导致 user: "0:0" # root 绕过 ZAMMAD-004、zammad-postgresql 被误判为应用服务跳过 DB 规则、以及 6.5.5 被误标为 CRITICAL；现精细分层输出 SARIF 2.1.0 并通过全部回归测试。

## 快速运行与复验

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

## 参照项目与差距分析

- https://zammad.com/en/advisories/cve-2026-102489-cve-2026-102490
- https://github.com/advisories/ghsa-hgff-g8g3-4xr8
- https://github.com/scipy/scipy

- 本作品针对上述参照项目的体量或通用抽象，实现了轻量级、零外部重依赖、可直接单命令复现与单测验证的独立教学/工程版本，并补齐了边界防护与对抗评审回归测试。

## 真实需求证据

- https://zammad.com/en/advisories/cve-2026-102489-cve-2026-102490
- https://github.com/advisories/ghsa-hgff-g8g3-4xr8
