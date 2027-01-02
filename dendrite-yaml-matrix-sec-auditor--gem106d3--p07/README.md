# Matrix Dendrite（dendrite.yaml）联邦通信安全配置审计器

- **项目编号**：`dendrite-yaml-matrix-sec-auditor--gem106d3--p07`（Batch 106 / `20270102-gem-106d3` / `P07`）
- **类别**：`C` — 真实安全需求配置审计与协议调试工具
- **入口文件**：`audit_dendrite.py`
- **探索研发项目**：否（1 名独立评审）
- **真实需求证据**：是
- **当前状态**：`V3 已完成`

## 项目概述

面向自托管 Matrix 联邦服务器安全需求，离线审计 `dendrite.yaml` 的 12 项安全风险（开放注册与弱共享密钥、禁用联邦 TLS 校验、SQLite 生产库或弱数据库凭据、明文连接非本机 DB、无限制媒体上传与调试端点暴露等）。

## V0—V3 迭代记录

1. **V0**：完成全历史 1,680 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2（独立评审）**：独立评审 B（PASS_WITH_FIXES）指出：数据库连接串包含 IPv6 地址（如 `[::1]`）或复杂 URI 时，手工字符串分割提取 `db_host` 易误判本地回环地址。
4. **V3（修复与复验）**：改用标准库 `urllib.parse.urlparse` 精确解析 `db_host` 并兼容 IPv6 方括号语法，复跑自测通过：insecure_findings=12 (score=0)，hardened_score=100，malformed_caught=True。

## 权威参照（≥3）

- [Matrix Dendrite Official Documentation — Configuration Reference](https://element-hq.github.io/dendrite/installation/manualconfig)
- [Matrix Specification — Server-Server (Federation) API Security](https://spec.matrix.org/latest/server-server-api/)
- [OWASP Configuration Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Configuration_Cheat_Sheet.html)
