# VerneMQ 分布式 MQTT Broker (vernemq.conf) 离线安全配置审计器

- **项目 ID**：`vernemq-conf-mqtt-sec-auditor--gem101y7--p07`
- **批次 / 槽位**：`20270102-gem-101y7` / `P07`
- **分类**：C · 安全审计与工程基础设施
- **入口文件**：`audit_vernemq.py`
- **独立评审人数**：1 名
- **真实需求证据**：基于真实开源自托管运维/安全配置误配痛点与官方文档加固清单构建。

## 项目简介

面向物联网 VerneMQ 集群的离线 vernemq.conf 安全配置审计器，检测匿名接入、IPv4/IPv6 全网卡明文 TCP/WS/HTTP 监听、mTLS 缺失、弱 TLS 版本及主题 ACL 插件关闭（8 条规则）。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,600 项目零重叠核查、真实权威参照调研与规格冻结。
- **V1（核心实现与首轮验证）**：完成可运行源码、单元测试/数值核验或 12 种子对照实验。
- **V2（独立评审）**：完成 1 名独立只读评审，形成缺陷与改进清单。
- **V3（修复与复验）**：采纳独立评审意见，扩展全网卡绑定识别覆盖 IPv6 ([::]: / :::) 以及全部 listener.ws.* 与 listener.http.* 监听键，并新增文件读取异常处理与 V3 回归自测。

## 权威参照（≥3）

- [VerneMQ Official Configuration & Listeners Docs](https://docs.vernemq.com/configuring-vernemq/listeners)
- [OASIS MQTT v5.0 Security Considerations](https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html)
- [OWASP IoT Top 10 Security Risks](https://owasp.org/www-project-internet-of-things/)
