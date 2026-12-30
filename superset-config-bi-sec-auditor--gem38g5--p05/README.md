# Apache Superset superset_config.py AST 安全审计器

- **项目 ID**：`superset-config-bi-sec-auditor--gem38g5--p05`
- **所属批次**：`20261231-gem-38g5`（槽位 `P05`，类别 `C` — 真实运维安全审计与协议调试工具）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`audit_superset.py`
- **独立评审**：1 名独立只读评审员

## 项目简介
基于 Python AST 静态审计 Apache Superset 生产配置，检测硬编码/含默认回退的 SECRET_KEY、内联数据库凭据、关闭 CSRF/Talisman/Cookie Secure、匿名 PUBLIC_ROLE_LIKE、启用 JS 控件与无上限 SQL_MAX_ROW 等 8 项高危配置。

## 真实需求证据
Apache Superset 曾因默认 SECRET_KEY（CVE-2023-27524）导致大规模会话伪造与 RCE，生产环境静态核查 superset_config.py 是 BI 平台安全门禁的刚需。

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 1 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：V2 独立评审发现 os.getenv('SECRET_KEY','changeme') 硬编码回退绕过、漏检 FEATURE_FLAGS 字典、ast.walk 误采死分支及 SQL_MAX_ROW<=0 未报（MAJOR）；V3 改为仅扫描顶层 Assign/AnnAssign、拦截非空硬编码默认回退、解析 FEATURE_FLAGS 字典并覆盖 SQL_MAX_ROW<=0，对抗自测通过（insecure=8, hardened=0）。

## 权威参照
- [Apache Superset Docs — Configuring Superset & Security](https://superset.apache.org/docs/configuration/configuring-superset/)
- [NVD — CVE-2023-27524 Apache Superset Default SECRET_KEY](https://nvd.nist.gov/vuln/detail/CVE-2023-27524)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
