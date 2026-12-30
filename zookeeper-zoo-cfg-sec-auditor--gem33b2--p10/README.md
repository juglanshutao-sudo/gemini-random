# P10 — Apache ZooKeeper (zoo.cfg) 认证、TLS 与四字命令安全审计器

- **项目 ID**：`zookeeper-zoo-cfg-sec-auditor--gem33b2--p10`
- **所属批次**：`20261231-gem-33b2`
- **类别**：`C`（安全配置审计与协议合规工程工具）
- **入口文件**：`zookeeper_auditor.py`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

静态解析 Apache ZooKeeper zoo.cfg（兼容 Java .properties 注释语义），审计 4lw.commands.whitelist=*、skipACL=yes、SASLAuthenticationProvider 与 requireClientAuthScheme=sasl 完整性、明文 clientPort 双端口暴露、sslQuorum 与 AdminServer 通配绑定（含 IPv6 [::]）。

## 真实需求证据

Kafka/Hadoop/HBase 分布式集群的 ZooKeeper 实例因开放 4lw=*、遗留明文 clientPort 或未强制 requireClientAuthScheme=sasl 导致未授权读写元数据与集群瘫痪。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`zookeeper_auditor.py`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #2 提出 2 项 MAJOR 与 1 项 MINOR：ZK-003 须同时强制 requireClientAuthScheme=sasl，ZK-004 须在双端口共存时仍告警明文 clientPort，注释解析需遵循 Java .properties 规范并覆盖 IPv6 通配符。
- **V3**：V3 完整修复 ZK-003/ZK-004/ZK-006 与解析器，并更新加固与漏洞自测套件，复验 --self-test 2/2 PASSED。

## 权威参照

- [Apache ZooKeeper Official Administrator's Guide — Security & TLS](https://zookeeper.apache.org/doc/current/zookeeperAdmin.html)
- [Apache ZooKeeper Programmer's Guide — ACLs & SASL Authentication](https://zookeeper.apache.org/doc/current/zookeeperProgrammers.html)
- [Apache ZooKeeper 4-Letter Words Whitelist & AdminServer Security](https://zookeeper.apache.org/doc/current/zookeeperAdmin.html#sc_4lw)
