# Elasticsearch elasticsearch.yml 安全基线离线审计器

- **项目编号**：`elasticsearch-yml-sec-auditor--gem20a7--p06`（Batch `20261230-gem-20a7` / `P06`）
- **类别**：`C` — 安全审计与配置治理
- **入口文件**：`es_sec_audit.py`
- **当前状态**：`已完成`（`V3`）

## 简介

基于 PyYAML 的 elasticsearch.yml 离线安全审计器，支持嵌套/点号扁平化解析，检测 xpack.security 缺省或关闭、HTTP/Transport TLS 缺失、非回环监听、正则通配符 CORS、匿名访问及 reindex 远程通配符。

## 真实需求证据

未启用 xpack.security 或误配 network.host: 0.0.0.0 与通配符 CORS 的 Elasticsearch 集群长期高居云安全数据泄露榜首，离线静态审计 elasticsearch.yml 是 DevSecOps 上线前必检环节。

## 迭代记录（V0–V3）

- **V0**：完成历史 304 项目程序化零重叠查重并在 `lab/coordination` 登记立项。
- **V1**：完成核心功能实现、单元测试 / 数值验证脚本与首轮基准图表生成。
- **V2**：独立评审 #2 指出 3 个 MAJOR 漏报：省略 xpack.security.enabled 或字符串 'false' 绕过 ES-001、CORS 正则通配 '/^.*$/' 绕过 ES-005、'[::]'/'_site_'/内网直绑绕过 ES-004，并建议补充 reindex 规则与 CI 退出码。
- **V3**：修复布尔值严格解析与缺省即告警（ES-001）、改为回环白名单拦截所有非回环 network.host（ES-004）、扩展 CORS 通配正则检测（ES-005）、新增 reindex.remote.whitelist 通配符审计（ES-007）及非零退出码，--self-test PASS。

## 参考资料

- [Elastic Docs — Security settings in Elasticsearch](https://www.elastic.co/guide/en/elasticsearch/reference/current/security-settings.html)
- [Elastic Docs — Configure TLS for Elasticsearch](https://www.elastic.co/guide/en/elasticsearch/reference/current/security-basic-setup-https.html)
- [CIS Benchmark / Elastic Security Hardening Principles](https://www.elastic.co/guide/en/elasticsearch/reference/current/secure-cluster.html)
