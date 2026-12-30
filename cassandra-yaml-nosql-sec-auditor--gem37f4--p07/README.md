# Apache Cassandra cassandra.yaml 静态安全审计器

- **项目 ID**：`cassandra-yaml-nosql-sec-auditor--gem37f4--p07`
- **所属批次**：`20261231-gem-37f4`（槽位 `P07`，类别 `C` — 真实运维安全审计与协议调试工具）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`audit_cassandra.py`
- **独立评审**：1 名独立只读评审员

## 项目简介
检测 Apache Cassandra 集群配置中的 AllowAllAuthenticator/Authorizer、未启用客户端/节点间 TLS、rpc_address 通配绑定、危险 UDF 执行及缺失审计日志等 7 项风险。

## 真实需求证据
Cassandra 默认配置采用 AllowAllAuthenticator 且关闭加密，未加固集群直接暴露 CQL 9042 端口在云安全态势评估（CSPM）中属于高发严重误配置。

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 1 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：V2 独立评审指出短名严格匹配导致合法 FQCN（org.apache.cassandra.auth.PasswordAuthenticator 等）误报、引号内 # 被误切及单层缩进局限；V3 升级为栈式层级 YAML 路径解析、支持完整 FQCN 与引号感知注释剥离，自测通过（insecure=7, hardened=0）。

## 权威参照
- [Apache Cassandra Docs — Security & Authentication](https://cassandra.apache.org/doc/latest/cassandra/managing/operating/security.html)
- [Apache Cassandra Docs — Client & Internode Encryption](https://cassandra.apache.org/doc/latest/cassandra/managing/operating/security.html#encryption)
- [CIS Apache Cassandra Benchmark Overview](https://www.cisecurity.org/benchmarks)
