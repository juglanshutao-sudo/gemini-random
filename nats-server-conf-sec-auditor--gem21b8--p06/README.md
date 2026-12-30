# NATS Server 配置文件离线安全基线审计工具

- **项目 ID**：`nats-server-conf-sec-auditor--gem21b8--p06`
- **所属批次**：`20261230-gem-21b8`（槽位 `P06`）
- **分类**：C — 安全审计与配置治理
- **定位与评审**：含真实需求证据（1 名独立评审）
- **入口文件**：`nats_sec_audit.py`

## 项目简介

离线审计 nats-server.conf 的消息总线安全基线 CLI，采用括号深度平衡解析器提取嵌套 tls/authorization 块，检查公网绑定、明文端口、弱共享 token、监控端口暴露及 JetStream 存储上限。

## 真实需求证据

NATS 作为云原生微服务与边缘集群的核心消息总线，其配置文件支持多层嵌套块与多种鉴权机制，误配通配符监听或弱静态 token 会直接暴露内部主题流量，亟需离线静态安全审计。

## 运行与验证

运行 `python3 nats_sec_audit.py --self-test` 或 `python3 nats_sec_audit.py nats-server.conf`。

## V0–V3 迭代记录

- **V0**：完成历史 320 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-21b8。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #2 发现 1 个 CRITICAL 缺陷（非贪婪正则提取 tls { ... } 遇嵌套花括号截断导致误报/漏报）及 2 个 MAJOR 缺陷（弱 token 正则漏检含特殊字符弱密钥、仅声明 port: 4222 未写 listen 时未按通配符暴露告警、https_port: 0 误报）。
- **V3**：实现括号深度平衡块提取器与引号安全注释剥离器，修复含特殊字符弱 token 检测、裸 port 通配符暴露检测与 https_port: 0 豁免，--self-test 全量 PASS（bad=5, good=0, nested_tls_and_quotes=PASS）。

## 权威参照

- [NATS Official Docs — Securing NATS Server](https://docs.nats.io/running-a-nats-service/configuration/securing_nats)
- [NATS Official Docs — Configuration File Syntax](https://docs.nats.io/running-a-nats-service/configuration)
- [CNCF — Cloud Native Security Whitepaper](https://github.com/cncf/tag-security/blob/main/security-whitepaper/v2/cloud-native-security-whitepaper.md)
