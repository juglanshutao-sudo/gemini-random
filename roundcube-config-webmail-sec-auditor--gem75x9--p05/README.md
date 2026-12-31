# Roundcube Webmail (config.inc.php) 离线安全配置审计器

- **项目编号**：`roundcube-config-webmail-sec-auditor--gem75x9--p05`（Batch `20270101-gem-75x9` / `P05`）
- **类别**：C · 自托管配置与协议离线安全审计工具
- **入口文件**：`audit_roundcube.py`
- **独立评审**：1 名独立评审员已完成审阅并复验通过（V3）

## 项目简介

零外部依赖的 Roundcube Webmail PHP 配置离线安全审计 CLI，覆盖弱/默认 des_key、未启用 force_https/use_https、明文 IMAP/SMTP（支持数组形式）、URL 编码弱数据库口令、关闭 ip_check、宽松 session_samesite、生产环境调试开关及高危插件等 12 项规则。

## 真实需求证据

Roundcube 是全球部署最广泛的自托管开源 Webmail 之一；运维人员常遗留默认 24 字节示例 des_key、明文 imap_host/smtp_host、生产调试开关或弱数据库凭据，导致会话伪造与邮件凭据泄露。

## V0–V3 迭代记录

- **V0**：完成历史 1,184 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 NEEDS_FIX：指出正则 `.*?;` 会在引号内分号处截断 DSN 密码、RC-006 未处理数组形式 smtp_host、RC-007 未对 URL 编码密码执行 unquote、RC-010 受 Python `True == 1` 陷阱影响导致布尔调试开关漏报。
- **V3**：将目录规范移至仓库根目录；重构为引号感知的 PHP 赋值扫描器，RC-006 支持列表 smtp_host，RC-007 增加 urllib.parse.unquote 解码，RC-010 显式区分 bool 与 int；自测（vulnerable=12, hardened=0）及边界回归全部通过。

## 权威参考资料

- [Roundcube Webmail — Configuration & Security Best Practices](https://github.com/roundcube/roundcubemail/wiki/Configuration)
- [Roundcube Security Advisories](https://roundcube.net/news/)
- [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
