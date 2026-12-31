# Readeck 稍后阅读服务 TOML/.env 离线安全配置审计器

- **项目 ID**：`readeck-toml-readlater-sec-auditor--gem63j6--p05`
- **所属批次**：`20261231-gem-63j6`（槽位 `P05`）
- **类别**：C · 真实需求安全配置审计与协议调试器
- **入口文件**：`audit_readeck.py`
- **独立评审人数**：1

## 项目简介

面向自托管稍后阅读服务 Readeck 的离线 config.toml + .env 安全配置审计 CLI，覆盖 9 类生产高危项（RDK-001~009：弱/占位 secret_key、通配符监听、空/通配 allowed_hosts、未受限 X-Forwarded/0.0.0.0/0 代理信任、远程 PostgreSQL 无 TLS 或弱密、SMTP 明文与占位口令、调试日志）。V3 修复引号后行内注释、CIDR 通配代理、大小写不敏感 DSN、词边界占位符并补齐 RDK-008 自测（9/9 通过）。

## V0–V3 迭代与评审记录

- **V0**：完成历史 992 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证与首轮自检。
- **V2**：独立评审员 B 评 REQUEST_CHANGES：指出 parse_env 未正确剥离引号值后的行内 # 注释、RDK-004 遗漏 0.0.0.0/0 与 ::/0 通配 CIDR、db_src 协议头区分大小写、PLACEHOLDER_PATTERNS 的 ^ 锚点漏检中段占位符，以及自测未覆盖 RDK-008。
- **V3**：已全部修复上述 5 项缺陷并扩充 --self-test 覆盖 RDK-001~RDK-009（bad_score=0, good_score=100, PASS）。

## 参考资料

- [Readeck Official Documentation — Configuration Reference](https://readeck.org/en/docs/configuration)
- [Readeck Source Repository — codeberg.org/readeck/readeck](https://codeberg.org/readeck/readeck)
- [OWASP Cheat Sheet Series — Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
