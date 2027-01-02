# P07 · Apache Pulsar broker.conf 离线安全基线审计器

- **项目 ID**: `pulsar-broker-conf-sec-auditor--gem113k0--p07`
- **所属批次**: `20270102-gem-113k0` (`gem113k0`)
- **分类**: `C` — 真实工程安全审计与协议诊断工具
- **入口文件**: `pulsar_auditor.py`
- **迭代阶段**: `V3`（已完成）
- **独立评审数**: `1`

## 项目简介

离线解析 Apache Pulsar Java properties 格式 broker.conf 并执行 8 条生产安全基线审计（鉴权/授权关闭、匿名与过宽 superUserRoles、Broker/Admin TLS 缺失、弱 TLS 协议、Broker/BookKeeper 东西向加密缺失、内联明文 tokenSecretKey 与自动建 Topic DoS）。

## 真实需求证据

真实生产痛点：Apache Pulsar 默认 broker.conf 关闭鉴权/授权、允许自动建 Topic 且常在配置中内联明文 tokenSecretKey 或遗漏 BookKeeper 东西向 TLS 认证，容易导致多租户越权与 Topic 爆炸 DoS。

## 迭代记录（V0–V3）

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（A）指出 3 项解析与大小写问题（Needs-Fix）：偶个尾部反斜杠误触发续行、未支持 Java properties 空白键值分隔符、PULSAR-005 协议名大小写敏感。
- **V3**: 按连续尾部反斜杠奇偶性判定续行、支持空白键值分隔符并将 TLS 弱协议匹配改为大小写不敏感；全部 8 条规则及回归测试通过。

## 权威参照（≥3）

- [Apache Pulsar Documentation — Security Overview & Hardening](https://pulsar.apache.org/docs/security-overview/)
- [Apache Pulsar Reference — broker.conf Configuration](https://pulsar.apache.org/reference/#/latest/config/reference-configuration-broker)
- [Java Properties File Format Specification](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/Properties.html)
