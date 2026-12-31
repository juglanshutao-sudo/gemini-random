# Baikal CalDAV/CardDAV (baikal.yaml) 离线安全配置审计器

- **项目编号**：`baikal-yaml-caldav-sec-auditor--gem75x9--p10`（Batch `20270101-gem-75x9` / `P10`）
- **类别**：C · 自托管配置与协议离线安全审计工具
- **入口文件**：`audit_baikal.py`
- **独立评审**：1 名独立评审员已完成审阅并复验通过（V3）

## 项目简介

纯 Python 离线 Baikal CalDAV/CardDAV `baikal.yaml` 安全配置审计 CLI，覆盖管理员密码哈希强度、无 HTTPS 强制的 Basic 认证、空 auth_realm、MySQL root/弱密码/无远程 TLS CA 证书、Webroot 内 SQLite 暴露及弱加密密钥等 9+ 项规则。

## 真实需求证据

Baikal 作为轻量级自托管 CalDAV/CardDAV 通讯录与日历服务，常部署在共享 PHP 主机或 Docker 中；若 SQLite 数据库置于 Web 根目录或未强制 HTTPS 使用 Basic 认证，将直接泄露个人日程与联系人数据。

## V0–V3 迭代记录

- **V0**：完成历史 1,184 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 NEEDS_FIX：指出 `_parse_yaml_scalar` 无法剥离引号标量后的行内注释、缩进计算未展开 Tab、SQLite Webroot 检测路径偏窄，且 `BK-003`/`BK-006` 存在规则 ID 复用。
- **V3**：将目录规范归位至仓库根目录；支持引号标量尾注释解析、Tab 缩进展平、扩展 `/var/www/`、`htdocs/`、`/srv/www/` Webroot 检测，并将子规则唯一编号为 `BK-003B`/`BK-006B`；自测（vulnerable=9, hardened=0）与边界回归全通过。

## 权威参考资料

- [Baikal Official Repository & Configuration Documentation](https://github.com/sabre-io/Baikal)
- [IETF RFC 4791 — Calendaring Extensions to WebDAV (CalDAV)](https://datatracker.ietf.org/doc/html/rfc4791)
- [OWASP Password Storage & Transport Layer Security Cheat Sheets](https://cheatsheetseries.owasp.org/)
