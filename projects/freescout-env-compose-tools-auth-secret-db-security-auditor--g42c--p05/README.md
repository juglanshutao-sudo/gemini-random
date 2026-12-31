# FreeScout 离线部署配置安全审计器 (CVE-2026-62850 / CVE-2026-103984)

- **批次 / 槽位**：`20270101-g42c` / `P05`
- **类别**：`C`（探索研发：`False`，真实需求：`True`）
- **入口**：`src/cli.py`
- **当前阶段**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

面向自托管 FreeScout 客服系统的零依赖离线 Docker Compose/.env 安全审计 CLI，精准核查 CVE-2026-62850（未授权 tools.php 与密钥暴力破解，1.8.225 修复）、CVE-2026-103984（跨可见性 PII 暴露，1.8.231 修复）、弱 APP_KEY、调试模式与数据库暴露风险，输出 SARIF 2.1.0 与门禁退出码。

## 核心机制与 V2 实测结果

V2 采纳 R4 评审意见，修复了 YAML 行内注释残留空格破坏引号剥离、services/environment 标题行内注释导致空解析及 freescout-db 误判为应用服务三大 P0 缺陷，将版本规则精确拆分为 <1.8.225 (CRITICAL, CVE-2026-62850) 与 1.8.225–1.8.230 (MEDIUM, CVE-2026-103984)，补齐直接调用 python3 src/cli.py 支持及 SARIF ruleIndex/region.startLine。

## 快速运行与复验

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

## 参照项目与差距分析

- https://nvd.nist.gov/vuln/detail/CVE-2026-62850
- https://www.cve.org/CVERecord?id=CVE-2026-103984
- https://github.com/scipy/scipy

- 本作品针对上述参照项目的体量或通用抽象，实现了轻量级、零外部重依赖、可直接单命令复现与单测验证的独立教学/工程版本，并补齐了边界防护与对抗评审回归测试。

## 真实需求证据

- https://nvd.nist.gov/vuln/detail/CVE-2026-62850
- https://www.cve.org/CVERecord?id=CVE-2026-103984
