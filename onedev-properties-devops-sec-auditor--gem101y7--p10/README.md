# OneDev 自托管 DevOps 平台 (server.properties) 离线安全配置审计器

- **项目 ID**：`onedev-properties-devops-sec-auditor--gem101y7--p10`
- **批次 / 槽位**：`20270102-gem-101y7` / `P10`
- **分类**：C · 安全审计与工程基础设施
- **入口文件**：`audit_onedev.py`
- **独立评审人数**：1 名
- **真实需求证据**：基于真实开源自托管运维/安全配置误配痛点与官方文档加固清单构建。

## 项目简介

面向自托管 OneDev DevOps 平台的离线 server.properties 安全配置审计器，检测全网卡明文 HTTP、弱/短 keystore 与数据库口令、嵌入式 HSQLDB、PG/MySQL TLS 禁用或缺失及弱 cluster_secret（7 条规则）。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,600 项目零重叠核查、真实权威参照调研与规格冻结。
- **V1（核心实现与首轮验证）**：完成可运行源码、单元测试/数值核验或 12 种子对照实验。
- **V2（独立评审）**：完成 1 名独立只读评审，形成缺陷与改进清单。
- **V3（修复与复验）**：采纳独立评审意见，支持 Java properties 冒号分隔符，修正 OD-001 在同时配置 https_port 时仍检出明文 http_host=0.0.0.0/::，扩展 MySQL useSSL=false 与缺失 TLS 参数检测及 12 字符最小口令长度校验。

## 权威参照（≥3）

- [OneDev Official Server Configuration Documentation](https://docs.onedev.io/)
- [Java Properties File Format Specification (java.util.Properties)](https://docs.oracle.com/javase/8/docs/api/java/util/Properties.html)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
