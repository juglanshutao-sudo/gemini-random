# QuestDB `server.conf` 时序数据库离线安全配置审计器

- **项目编号**：`questdb-conf-tsdb-sec-auditor--gem91n6--p07`（批次 `20270101-gem-91n6` · 槽位 `P07`）
- **分类**：`C` — 零依赖安全审计与运维工具（真实需求证据）
- **迭代状态**：`V3` 已完成（独立评审数：`1`）

## 简介与核心结果

针对高性能时序数据库 QuestDB 的离线安全配置审计 CLI，覆盖 9 项生产高危项（HTTP 控制台公网暴露、免鉴权写 SQL、PG 线协议默认 admin/quest、ILP TCP/UDP 暴露、危险 cairo.sql.copy.root 路径等）。

## 快速运行

- 入口文件：`auditor.py`
- 运行方式：`python3 auditor.py`

## V0–V3 迭代与独立评审修复

- **V0**：完成历史批次去重登记与权威参照调研。
- **V1**：完成核心功能实现、单元测试/验证器/12 种子基准实验。
- **V2**：由 1 名独立只读子智能体执行代码与实验审查。
- **V3**：根据独立评审增强 parse_props 支持 Java Properties `:` 分隔符与行内 #/! 注释/引号剥离，并对 cairo.sql.copy.root 做末尾斜杠归一化（捕获 /etc/ 等绕过）。

## 权威参照（References）

- [QuestDB Official Documentation — Configuration (server.conf)](https://questdb.io/docs/reference/configuration/)
- [QuestDB Official Documentation — Security & Authentication](https://questdb.io/docs/operations/security/)
- [QuestDB Official Documentation — InfluxDB Line Protocol (ILP) Auth](https://questdb.io/docs/reference/api/ilp/authenticate/)
