# LLDAP 轻量身份认证服务 TOML/.env 安全配置审计器

- **项目编号**：`lldap-toml-auth-sec-auditor--gem61g4--p06`（批次 `20261231-gem-61g4` · 槽位 `P06`）
- **分类**：C · 自托管基础设施与协议安全审计工具
- **入口文件**：`lldap_auditor.py`
- **独立评审数**：1
- **当前阶段**：V3（已完成）
- **真实需求证据**：LLDAP 官方文档与自托管社区多次警示用户直接沿用模板中的 `REPLACE_WITH_RANDOM` jwt_secret/key_seed、在非回环地址开放明文 LDAP 3890 端口或忘记关闭 `force_ldap_user_pass_reset` 导致令牌伪造与管理员凭据泄露。

## 项目概述

针对自托管轻量 LDAP 服务 LLDAP 的 `lldap_config.toml` 与 `.env`，零依赖离线审计 9 项安全基线：jwt_secret、key_seed、ldap_user_pass、force_ldap_user_pass_reset、非回环明文 LDAP/LDAPS、明文 http_url、verbose 日志、未加密 SMTP 密码重置及弱/畸形 database_url。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 960 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/基准验证与图表生成。
- **V2**：独立评审员 B 评定 PASS_WITH_FIXES：指出 `load_config` 静默吞掉 `tomllib` 解析异常可能掩盖损坏的 TOML 文件；建议对 `.toml` 严格报错、为 `parse_dotenv` 增加键名正则约束、在 `LLDAP-009` 捕获畸形 `database_url` 并增加 CLI 异常处理。
- **V3**：为 `.toml` 模式启用 `strict_toml` 异常传播与 CLI 友好错误码、补充 `.env` 键名正则校验、`LLDAP-009` 畸形 URI 告警，回归验证损坏 TOML 正确抛出 `TOMLDecodeError` 且全部自测通过。

## 权威参考资料

- [LLDAP GitHub Repository — lldap_config.docker_template.toml](https://github.com/lldap/lldap/blob/main/lldap_config.docker_template.toml)
- [LLDAP Documentation — Configuration & LDAPS Hardening](https://github.com/lldap/lldap#configuration)
- [Python 3.11+ Standard Library — tomllib Specification](https://docs.python.org/3/library/tomllib.html)
