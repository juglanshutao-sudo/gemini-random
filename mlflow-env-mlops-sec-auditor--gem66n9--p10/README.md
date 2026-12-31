# MLflow .env MLOps 实验追踪服务器零依赖安全审计器

- **项目编号**：`P10` (`mlflow-env-mlops-sec-auditor--gem66n9--p10`)
- **所属批次**：`20261231-gem-66n9`
- **分类**：C · 真实需求安全审计、协议调试与工程工具
- **入口文件**：`audit_mlflow.py`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

面向 MLflow Tracking Server 部署的零依赖 Python .env 静态安全审计 CLI，覆盖明文远程 Tracking URI（MLF-001）、SSL 校验关闭（MLF-002）、弱密码与不完整鉴权（MLF-003/003B）、通配符允许主机（MLF-004）、静态 AWS AKIA 密钥（MLF-005）、明文 S3（MLF-006）及数据库 TLS 校验（MLF-007）。

## 真实需求证据

开源 MLOps 追踪服务 MLflow 曾多次因公网无鉴权暴露、MLFLOW_SERVER_ALLOWED_HOSTS=* 引发 DNS Rebinding、明文 HTTP Tracking/S3 端点、静态 AKIA AWS 密钥及数据库未启 TLS 导致模型权重与实验数据泄露，亟需离线零依赖部署前 .env 安全体检工具。

## 迭代与独立评审记录

- **V0**：完成历史 1,040 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/验证脚本或 12 种子多基线实验。
- **V2**：独立评审员 B 评 PASS_WITH_MINOR_FIXES：建议 MLF-004 对逗号分隔主机列表做 strip、MLF-007 通过 urlparse+parse_qs 覆盖 psycopg2/mariadb/verify-full 并校验 ssl_disabled、MLF-003B 在仅有用户名无密码且无 token 时仍告警。
- **V3**：已完整应用评审员 B 的 3 项改进，复跑 --self-test 确认全部 7 项高危配置精准命中且加固配置 0 误报（vuln=7, hardened=0）。

## 权威参照（≥3）

- [MLflow Official Documentation — Security & Authentication](https://mlflow.org/docs/latest/auth/index.html)
- [MLflow GitHub Repository — Tracking Server Configuration](https://github.com/mlflow/mlflow)
- [OWASP Machine Learning Security Top 10](https://owasp.org/www-project-machine-learning-security-top-10/)
