# Apache Airflow airflow.cfg Fernet 密钥、Web 认证、CORS 与示例 DAG 安全审计器

- **槽位 / 批次**: `P08` / `20261230-g19y`
- **分类**: `C` | **探索研发**: `否` | **真实需求**: `是`
- **入口**: `src/auditor.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

离线审计 Apache Airflow airflow.cfg INI 配置文件，检测缺失/弱 fernet_key 与 webserver.secret_key、不安全 api.auth_backends、load_examples=True、expose_config=True、通配 CORS 与明文 sql_alchemy_conn 口令，支持 Text/JSON/SARIF 2.1.0。

## 核心机制

采用自定义行内注释剥离与 configparser 组合解析，区分合法环境变量占位符与硬编码明文密码，并针对 Fernet Base64 密钥长度和熵值做严格验证。

## V2–V3 实测结果与验收结论

V2 红队整改后单元测试全通，封堵行内 #/; 注释拼接绕过与默认 temporary_key，精准检出 expose_config、弱 Fernet/secret_key、宽松 auth_backends 与明文数据库连接串，加固配置零误报。

## V2 独立对抗评审整改摘要

- 增加 INI 值行内注释剥离，修复 `expose_config = True # comment` 漏报问题。
- 补齐 sql_alchemy_conn 明文口令识别与 Fernet 密钥长度/占位符区分。

## 公开可核验需求证据

- https://nvd.nist.gov/vuln/detail/CVE-2024-45784
- https://nvd.nist.gov/vuln/detail/cve-2024-39877
- https://nvd.nist.gov/vuln/detail/CVE-2024-29733
- https://nvd.nist.gov/vuln/detail/cve-2023-46288

## 参考项目与文献

- https://airflow.apache.org/docs/apache-airflow/stable/configurations-ref.html
- https://airflow.apache.org/docs/apache-airflow/stable/security/security_model.html
- https://airflow.apache.org/docs/apache-airflow/stable/security/secrets/fernet.html
- https://airflow.apache.org/docs/apache-airflow/stable/security/secrets/index.html
