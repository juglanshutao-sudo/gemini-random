# P06 · InfluxDB v2 config.toml 与 .env 离线安全基线审计器

- **项目 ID**: `influxdb-v2-config-sec-auditor--gem113k0--p06`
- **所属批次**: `20270102-gem-113k0` (`gem113k0`)
- **分类**: `C` — 真实工程安全审计与协议诊断工具
- **入口文件**: `influxdb_auditor.py`
- **迭代阶段**: `V3`（已完成）
- **独立评审数**: `1`

## 项目简介

离线审计 InfluxDB v2 config.toml 与容器引导 .env，检查 8 条安全基线（TLS 缺失、弱 TLS 版本、/debug/pprof 暴露、Flux SSRF hardening 关闭、弱引导管理员令牌、公网 Web UI 暴露、遥测开启、会话过长或无界查询内存）并输出量化评分。

## 真实需求证据

真实生产痛点：InfluxDB v2 默认以明文 HTTP、开启 /debug/pprof、关闭 Flux SSRF hardening-enabled 及无上限 query-memory-bytes 运行，容器化部署亦常见硬编码弱引导管理员令牌，亟需离线静态检查工具在上线前拦截。

## 迭代记录（V0–V3）

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（A）指出 4 项健壮性问题（Needs-Fix）：session-length 传 '30m'/'2h' 或空串会触发 ValueError、负值 query-memory-bytes 逃逸 INFLUX-008、.env 引号内 # 注释与无端口通配地址 0.0.0.0 未覆盖。
- **V3**: 实现安全时长/整数解析器、将 INFLUX-008 扩展至 q_mem<=0、升级引号感知 .env 解析及无端口公网监听识别，全部 8 条规则及回归用例自测通过。

## 权威参照（≥3）

- [InfluxDB v2 Official Documentation — Configuration Options](https://docs.influxdata.com/influxdb/v2/reference/config-options/)
- [InfluxDB v2 Security & TLS Hardening Guide](https://docs.influxdata.com/influxdb/v2/admin/security/enable-tls/)
- [CIS Benchmark & OWASP SSRF Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
