# Kanboard 自托管看板 config.php 安全审计器

- **项目 ID**：`kanboard-php-kanban-sec-auditor--gem58d1--p07`
- **所属批次**：`20261231-gem-58d1`（槽位 `P07`）
- **分类**：C · 自托管配置与前端安全离线审计工具
- **入口文件**：`audit_kanboard.py`
- **当前阶段**：`V3`（已完成）｜**独立评审人次**：`1`

## 项目简介

零依赖 Python CLI，离线审计 Kanboard `config.php` 中的 `define(...)` 安全配置，覆盖 `DEBUG`、弱数据库/LDAP 密码、不安全反向代理认证头、关闭 `HIDE_LOGIN_FORM`/弱会话配置及明文外部链接风险，支持 PHP 注释剥离与含 `)`、`;`、转义引号的字符串字面量完整解析。

## 真实需求证据

Kanboard 官方配置指南与安全公告多次提醒运维者在 `config.php` 中关闭 `DEBUG`、强化 `DB_PASSWORD`/`LDAP_PASSWORD` 并谨慎启用 `REVERSE_PROXY_AUTH`，避免认证绕过与敏感信息泄露。

## 实测与验收结果

- `python3 audit_kanboard.py --self-test` 输出 `insecure_findings=7, secure_findings=0`；含 `)` / `;` / 转义引号密码解析回归 PASS。

## 迭代记录（V0 → V3）

- **V0**：完成历史 912 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 审核 WARN：`--self-test` 通过（7/0），但 `parse_php_defines()` 正则 `[^;)]+?` 会截断或丢弃包含 `)` 或 `;` 的 PHP 引号字符串密码。
- **V3**：采纳评审员 B 意见：重写 `parse_php_defines()` 为引号感知正则并处理 `\'`/`\"` 转义；复跑 `--self-test`（7/0）及含 `a)b;c'd`、`x);y` 密码回归测试全通过。

## 权威参照（≥ 3 项）

- [Kanboard Docs — Configuration File (config.php)](https://docs.kanboard.org/v1/admin/config/)
- [Kanboard Docs — Security & Reverse Proxy Authentication](https://docs.kanboard.org/v1/admin/reverse_proxy_authentication/)
- [OWASP PHP Configuration Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/PHP_Configuration_Cheat_Sheet.html)
