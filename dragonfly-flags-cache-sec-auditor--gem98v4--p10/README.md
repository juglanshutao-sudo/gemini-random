# DragonflyDB 内存缓存启动参数离线安全审计器

- **项目编号**：`dragonfly-flags-cache-sec-auditor--gem98v4--p10`（批次 `20270101-gem-98v4` / 槽位 `P10`）
- **类别**：`C` — 真实生态配置与协议离线安全审计工具
- **入口文件**：`dragonfly_auditor.py`
- **独立评审人数**：1 名（只读子智能体独立审查）
- **当前阶段**：`V3`（已完成并复验）
- **真实需求证据**：真实需求证据：DragonflyDB 作为高性能 Redis 替代品部署时，误暴露 --admin_port / --admin_nopass 或开放无鉴权 --memcached_port 是高危生产配置风险。

## 简介与核心结果

面向 DragonflyDB（Redis/Memcached 兼容现代内存缓存）CLI 启动参数的离线安全审计器，检测 DFLY-001~DFLY-008（公网绑定无密码/ACL、弱 requirepass、TLS 证书不全、管理端口暴露/admin_nopass、公网 Memcached 端口、明文 S3 快照端点与 allow-undeclared-keys Lua 标志）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史 1,552 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**：组织 1 名独立只读子智能体逐行审查源码、边界条件与实验设计。
- **V3**：响应独立评审 #1（Reviewer B）：_strip_comment 增加双引号转义状态机；新增 _is_loopback(addr) 正确解析 127.0.0.1:6379 与 [::1]:6379；移除死代码并扫描 default_lua_flags 全部出现项；自测与回归全通过（高危 0 分/7 项，加固 100 分/0 项）。

## 真实权威参照

- [DragonflyDB Official Documentation: Configuration Flags & Security](https://www.dragonflydb.io/docs/managing-dragonfly/flags)
- [DragonflyDB Official Documentation: TLS & ACL Authentication](https://www.dragonflydb.io/docs/managing-dragonfly/operator/authentication)
- [DragonflyDB GitHub Repository](https://github.com/dragonflydb/dragonfly)
