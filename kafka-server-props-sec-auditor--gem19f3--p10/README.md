# Apache Kafka server.properties 监听与 ACL 安全审计器 CLI

- **项目 ID**：`kafka-server-props-sec-auditor--gem19f3--p10`
- **所属批次**：`20261230-gem-19f3`（槽位 `P10`）
- **类别**：`C` — DevSecOps 与工程安全审计
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`
- **真实需求证据**：Kafka 集群默认启用 PLAINTEXT 监听与自动创建 Topic，且大量生产配置存在 SASL_PLAINTEXT 明文凭据或硬编码 JAAS/Keystore 密码，离线配置审计在 DevSecOps 中具备高复用价值。

## 项目简介

零依赖离线 Apache Kafka server.properties 安全审计 CLI（规则 KFK-001 至 KFK-006），支持 Java .properties 续行解析，检测 PLAINTEXT/SASL_PLAINTEXT 监听、Broker 间明文复制、ACL 缺失、mTLS 未强制、自动建 Topic 与硬编码凭据。

## 使用与验证

运行 `python3 kafka_sec_audit.py --self-test` 执行自测，或 `python3 kafka_sec_audit.py <server.properties> --json` 审计配置。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 288 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-19f3。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #2（CRITICAL）：V1 中 KFK-001/002 完全漏报 SASL_PLAINTEXT；parse_props 不支持 Java 尾反斜杠续行；空值 authorizer.class.name= 绕过 KFK-003；KFK-006 漏报 sasl.jaas.config 明文密码且命中首个 key 后提前 break。
- **V3**：补齐 PLAINTEXT 与 SASL_PLAINTEXT 检测并解析 inter.broker.listener.name 映射、实现 Java .properties 续行拼接、拦截空 authorizer.class.name、扩展审计 sasl.jaas.config 明文密码并移除提前 break；--self-test PASS（bad=8, good=0）。

## 权威参照（≥3）

- [Apache Kafka Official Security Documentation (Encryption, AuthN & AuthZ)](https://kafka.apache.org/documentation/#security)
- [Confluent Kafka Security Best Practices & ACL Guide](https://docs.confluent.io/platform/current/security/index.html)
- [NIST SP 800-52 Rev. 2 — TLS Configuration Guidelines](https://csrc.nist.gov/pubs/sp/800/52/r2/final)
