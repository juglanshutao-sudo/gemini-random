# Apache Airflow airflow.cfg 静态安全审计器

- **项目 ID**：`airflow-cfg-pipeline-sec-auditor--gem37f4--p05`
- **所属批次**：`20261231-gem-37f4`（槽位 `P05`，类别 `C` — 真实运维安全审计与协议调试工具）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`audit_airflow.py`
- **独立评审**：1 名独立只读评审员

## 项目简介
针对 Apache Airflow 生产部署常见配置泄露（明文 Fernet Key、Webserver Secret、SQLAlchemy 凭据、默认开放 API 认证、expose_config/stacktrace 等）提供 8 项零依赖静态规则审计。

## 真实需求证据
Apache Airflow 官方安全模型与生产加固文档反复强调 fernet_key、webserver.secret_key、api.auth_backends 与 expose_config 是数据编排集群最常见的横向移动与 RCE 入口。

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 1 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：V2 独立评审指出 api.auth_backends 子串匹配可被伪造后端名绕过、行内注释截断引号内字符且未识别 *_cmd 与小写环境变量引用；V3 改为逗号拆分精确白名单校验、引号感知注释剥离并支持 *_cmd 与大小写环境变量，自测通过（insecure=8, hardened=0, bypass_caught=True）。

## 权威参照
- [Apache Airflow Docs — Security Model & Production Hardening](https://airflow.apache.org/docs/apache-airflow/stable/security/index.html)
- [Apache Airflow Docs — Securing Connections & Secrets Backend](https://airflow.apache.org/docs/apache-airflow/stable/security/secrets/index.html)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
