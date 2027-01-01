# docker-mailserver (mailserver.env) 自建邮件服务器安全配置审计器

- **项目 ID**：`docker-mailserver-env-sec-auditor--gem94r9--p10`
- **批次**：`20270101-gem-94r9`（槽位 `P10` / 分类 `C - 安全配置审计与协议离线安全调试器`）
- **入口文件**：`audit_mailserver.py`
- **独立评审数**：1 名
- **真实需求证据**：自托管 docker-mailserver 常因 PERMIT_DOCKER 放宽、未开启 SPOOF_PROTECTION、缺失 Rspamd/DKIM/DMARC 或明文 TLS 配置而沦为垃圾邮件中继或遭受伪造发件攻击。

## 项目简介

离线审计 docker-mailserver 的 mailserver.env 配置文件，覆盖 10 项 CWE 映射邮件安全规则（SSL_TYPE、TLS_LEVEL、PERMIT_DOCKER 开放中继风险、SPOOF_PROTECTION、Fail2Ban、Rspamd、ClamAV、Postgrey/反垃圾与账户明文协议），内置 --self-test 全量通过。

## V3 评审修复与复验记录

响应 Reviewer-B 评审增强：改进 parse_env 支持剥离 shell export 前缀与引号感知行内 # 注释，自测与边缘解析测试均通过。

## 权威参照

- [docker-mailserver Official Documentation: Security & TLS](https://docker-mailserver.github.io/docker-mailserver/latest/config/security/ssl/)
- [docker-mailserver Environment Variables Reference](https://docker-mailserver.github.io/docker-mailserver/latest/config/environment/)
- [MITRE CWE-290: Authentication Bypass by Spoofing](https://cwe.mitre.org/data/definitions/290.html)
