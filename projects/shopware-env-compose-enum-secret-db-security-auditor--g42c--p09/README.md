# Shopware 离线部署配置安全审计器 (CVE-2026-31888)

- **批次 / 槽位**：`20270101-g42c` / `P09`
- **类别**：`C`（探索研发：`False`，真实需求：`True`）
- **入口**：`src/cli.py`
- **当前阶段**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

面向自托管 Shopware 6 电商平台的离线配置安全审计器，支持四段语义版本与 php8.2-6.x 镜像标签解析，核查 CVE-2026-31888（Store API 账号枚举，6.6.10.15 / 6.7.8.1 修复）、弱 APP_SECRET、开发模式与数据库暴露。

## 核心机制与 V2 实测结果

V2 修复了 php<X.Y>-<ver> 前缀标签无法解析的缺陷、行内注释截断与 shopware-mysql DB 分类错误，补齐直接 CLI 执行与 SARIF 2.1.0 ruleIndex/region.startLine。

## 快速运行与复验

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

## 参照项目与差距分析

- https://nvd.nist.gov/vuln/detail/CVE-2026-31888
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy

- 本作品针对上述参照项目的体量或通用抽象，实现了轻量级、零外部重依赖、可直接单命令复现与单测验证的独立教学/工程版本，并补齐了边界防护与对抗评审回归测试。

## 真实需求证据

- https://nvd.nist.gov/vuln/detail/CVE-2026-31888
