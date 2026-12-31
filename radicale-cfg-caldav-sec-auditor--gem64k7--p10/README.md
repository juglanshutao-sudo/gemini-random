# Radicale CalDAV/CardDAV 服务器 INI 配置安全审计器

- **项目编号**：`radicale-cfg-caldav-sec-auditor--gem64k7--p10`
- **所属批次**：`20261231-gem-64k7`（槽位 `P10`）
- **分类**：C · 真实需求安全审计、协议调试与工程工具
- **状态**：已完成（V3）
- **入口文件**：`audit_radicale.py`

## 项目概述

基于 Python 标准库 configparser 与 ipaddress 的 Radicale INI 配置安全审计器，覆盖 RAD-001 至 RAD-010 共 10 条规则（认证、弱哈希、登录限速、无 SSL 通配暴露、权限范围、连接/体量上限与 HSTS）。

## 真实需求证据

轻量自托管 CalDAV/CardDAV 服务 Radicale 默认配置面向本地开发，直接部署至公网时极易遗留 auth.type=none、明文/弱哈希 htpasswd、零登录延迟、公网无 SSL 暴露及跨用户读写权限，亟需轻量零依赖安全体检脚本。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 1,008 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 PASS_WITH_FIXES：指出缺失文件会被 ConfigParser.read 静默当作空配置、默认插值遇含 % 密码会崩溃、hosts 子串匹配易误报 10.0.0.0，且 RAD-002 漏列 sha512。
- **V3**：已改为 ConfigParser(interpolation=None) 并在读取前显式校验文件存在与解析异常；改用 ipaddress.is_unspecified 精确判定通配监听；将 sha512 纳入 RAD-002 弱哈希集合；--self-test 全通过（insecure=9/score=0, noauth=RAD-001, hardened=0/score=100）。

## 参考资料

- [Radicale Official Documentation — Configuration Reference](https://radicale.org/v3.html#configuration)
- [RFC 4791 — Calendaring Extensions to WebDAV (CalDAV)](https://datatracker.ietf.org/doc/html/rfc4791)
- [OWASP — Password Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
