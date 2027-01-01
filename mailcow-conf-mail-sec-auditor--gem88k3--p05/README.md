# Mailcow 自托管邮件服务器 `mailcow.conf` 离线安全配置审计器

- **项目编号**：`mailcow-conf-mail-sec-auditor--gem88k3--p05`
- **所属批次**：`20270101-gem-88k3` (`P05`)
- **类别**：C — 离线安全配置审计与协议调试工具
- **入口文件**：`audit_mailcow.py`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目摘要

面向自托管 Mailcow: dockerized 运维人员的零依赖离线安全审计 CLI，覆盖 MCW-001 至 MCW-010 共 10 条生产加固规则（SQL/Redis 端口回环校验、DBPASS/DBROOT 强口令、API_ALLOW_FROM CIDR /0 拦截、API_KEY 熵值、管理员代登、ACME/ClamAV 与密码哈希算法）。自测全通过（不安全样例检出 12 项 0 分，加固样例 0 项 100 分）。

## 真实需求证据

真实需求证据：自托管 Mailcow 实例常因误将 SQL_PORT/REDIS_PORT 暴露至 0.0.0.0、配置 API_ALLOW_FROM=0.0.0.0/0 或沿用 MD5-CRYPT 而在公网遭数据库爆破与邮件代发滥用；运维团队需要无需联网、可直接集成进 CI/CD 的离线 mailcow.conf 静态审计器。

## 迭代记录（V0—V3）

- **V0**：完成历史 1,392 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成可运行核心实现、自动化自测脚本（及探索实验 12 种子对照基准与可视化图表）。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：根据安全评审意见完成 V3 修复：修正 parse_env_conf 成对引号与行内 # 注释解析、使用精确主机解析器拦截 127.0.0.1.evil.com 绕过、引入 ipaddress.ip_network 拦截任意 /0 CIDR、扩展 PLAIN-MD5/CRYPT/DES-CRYPT/SMD5 传统哈希检测、覆盖 HTTP_BIND/HTTPS_BIND 通配符场景并增加 CLI 异常处理。

## 权威参考（≥3）

- [Mailcow: dockerized Official Documentation — Configuration & mailcow.conf](https://docs.mailcow.email/getstarted/install/)
- [Mailcow Security Advisories & Hardening Guidelines (GitHub)](https://github.com/mailcow/mailcow-dockerized/security)
- [OWASP Password Storage Cheat Sheet (Argon2id / bcrypt)](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
