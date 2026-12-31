# HumHub 离线部署配置安全审计器 (CVE-2026-115541 / CVE-2026-18526)

- **批次 / 槽位**：`20270101-g42c` / `P06`
- **类别**：`C`（探索研发：`False`，真实需求：`True`）
- **入口**：`src/cli.py`
- **当前阶段**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

面向自托管 HumHub 社交内网的离线配置安全审计工具，覆盖 CVE-2026-115541（好友对话框存储型 XSS，1.18.7/1.19.1 修复）与 CVE-2026-18526（oEmbed 存储型 XSS，1.18.5 修复）分支版本核查、Cookie 验证密钥强度、调试模式与数据库公网端口检测。

## 核心机制与 V2 实测结果

V2 同步加固公共解析引擎：修复行内注释剥离与 YAML 节头注释解析、优先识别 humhub-db 等数据库服务避免误报应用规则、支持直接执行 src/cli.py 并输出含 ruleIndex 与 region.startLine 的标准 SARIF 2.1.0。

## 快速运行与复验

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

## 参照项目与差距分析

- https://fluidattacks.com/advisories/toujours
- https://devin.ai/security/threats/gthreat-66b13ff10fee4ecdad8540db712e1204
- https://github.com/scipy/scipy

- 本作品针对上述参照项目的体量或通用抽象，实现了轻量级、零外部重依赖、可直接单命令复现与单测验证的独立教学/工程版本，并补齐了边界防护与对抗评审回归测试。

## 真实需求证据

- https://fluidattacks.com/advisories/toujours
- https://devin.ai/security/threats/gthreat-66b13ff10fee4ecdad8540db712e1204
