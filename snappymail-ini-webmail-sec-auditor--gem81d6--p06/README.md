# SnappyMail Webmail application.ini 安全配置审计器

- **项目编号**：`snappymail-ini-webmail-sec-auditor--gem81d6--p06`
- **所属批次**：`20270101-gem-81d6`（槽位 `P06`，类别 `C`）
- **主入口**：`audit_snappymail.py`
- **独立评审数**：1
- **状态**：已完成

## 项目简介

零依赖 Python CLI 静态安全审计器，覆盖 9 条 SnappyMail application.ini 安全规则（SM-001~009），检测暴露管理后台与明文/弱密码、关闭上游 IMAP/SMTP TLS 证书校验、允许自签名证书、缺失点击劫持防护、SameSite=None、生产 Debug 与远程无 TLS PDO DSN。

## 真实需求证据

自托管 SnappyMail 邮件客户端常因 application.ini 中开启 allow_admin_panel 却使用明文或默认密码、关闭 ssl.verify_certificate 导致 IMAP/SMTP 凭证遭中间人窃取，或开启 debug/level>=4 泄露认证日志，运维迫切需要离线静态基线审计。

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：完成核心功能、规则集或 12 种子基准实验实现与首轮自测。
- **V2**：完成 1 名独立评审员代码与实验审查。
- **V3**：Reviewer-B 指出 _parse_val 截断 PDO DSN 中分号、长明文 admin_password 绕过 SM-001 及 ssl=false 绕过 SM-009 → V3 改为仅剥离空白前缀注释、强制校验哈希前缀并用正则精确提取 host= 与有效 TLS 参数，自测与回归全过（hardened=100, insecure=0/9 findings）。

## 权威参考资料

- [SnappyMail Official GitHub & Configuration Wiki](https://github.com/the-djmaze/snappymail)
- [PHP PDO PostgreSQL & MySQL DSN TLS Parameters](https://www.php.net/manual/en/ref.pdo-pgsql.connection.php)
- [OWASP Web Security Testing Guide — Session & TLS](https://owasp.org/www-project-web-security-testing-guide/)
