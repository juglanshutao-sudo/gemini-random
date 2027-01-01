# VictoriaMetrics CLI Flags 时序数据库离线安全审计器

- **项目编号**：`victoriametrics-flags-tsdb-sec-auditor--gem98v4--p06`（批次 `20270101-gem-98v4` / 槽位 `P06`）
- **类别**：`C` — 真实生态配置与协议离线安全审计工具
- **入口文件**：`vm_auditor.py`
- **独立评审人数**：1 名（只读子智能体独立审查）
- **当前阶段**：`V3`（已完成并复验）
- **真实需求证据**：真实需求证据：VictoriaMetrics 生产自托管场景中，公网暴露 /api/v1/admin/tsdb/delete_series 或未设置 -deleteAuthKey/-snapshotAuthKey 导致数据被未授权清空是典型运维安全事故。

## 简介与核心结果

面向 VictoriaMetrics 单节点/集群启动参数与环境变量的离线安全审计器，覆盖 VM-001~VM-008（公网监听缺 TLS、缺 Basic Auth、弱/内联认证密钥、未保护的删除/快照/热重载管理端点、高危调试与数据保留期配置）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史 1,552 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**：组织 1 名独立只读子智能体逐行审查源码、边界条件与实验设计。
- **V3**：响应独立评审 #1（Reviewer B）：_strip_inline_comment 增加双引号内转义字符状态追踪；_is_loopback_listen 支持无方括号 ::1:8428 与 [::1]:8428；VM-003 仅豁免 file:// 路径而不再放行斜杠开头短密码；自测与回归全通过（高危 0 分/10 项，加固 100 分/0 项）。

## 真实权威参照

- [VictoriaMetrics Official Documentation: Security & Authorization Flags](https://docs.victoriametrics.com/single-server-victoriametrics/#security)
- [VictoriaMetrics Official Documentation: List of Command-Line Flags](https://docs.victoriametrics.com/single-server-victoriametrics/#list-of-command-line-flags)
- [VictoriaMetrics vmauth Authentication Proxy Guide](https://docs.victoriametrics.com/vmauth/)
