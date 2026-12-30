# Apache HTTPD 配置安全审计器（CIS Benchmark 对齐）

- **项目 ID**：`apache-httpd-sec-auditor--gem17d2--p05`
- **批次**：`20261230-gem-17d2`（槽位 `P05`）
- **类别**：`C` — DevSecOps 与工程安全审计
- **入口文件**：`apache_sec_audit.py`
- **独立评审数**：1 名
## 项目简介

零依赖离线 Apache httpd.conf/vhost 安全审计 CLI（规则 APA-001 至 APA-007），支持块级作用域栈、严格 Header 指令锚定与 ipaddress 回环 CIDR 校验。

## 真实需求证据

Apache HTTPD 长期暴露于 ServerTokens/ServerSignature 信息泄露、已弃用 TLSv1.0/1.1、Options Indexes 目录遍历及未限制 /server-status 监控端点（CVE-2021-41773 周边加固与 CIS Apache HTTP Server 2.4 Benchmark 是运维高频刚需）。

## V0–V3 迭代与独立评审闭环

- **V0**：零重叠查重（对照历史 256 项目）与 `lab/coordination` 登记。
- **V1**：完成核心功能实现、单元测试 / 数值校验与首轮实验运行。
- **V2（独立评审）**：独立评审 #2（MAJOR）：V1 中 APA-005 仅做子串匹配易被 CustomLog 或 Header unset 绕过；APA-007 误报 Require all denied 且未覆盖 LocationMatch；APA-001 吞掉 ServerSignature 缺失告警。
- **V3（修复复验）**：新增块级栈追踪（含 LocationMatch）、严格锚定 Header set/add/append/merge、使用 ipaddress 校验回环 CIDR 并放行 Require all denied、拆分 ServerTokens/ServerSignature 独立告警与精确 SSLProtocol 令牌匹配，自测全通过。

## 真实权威参照

- [Apache HTTP Server 2.4 Official Security Tips](https://httpd.apache.org/docs/2.4/misc/security_tips.html)
- [CIS Apache HTTP Server 2.4 Benchmark](https://www.cisecurity.org/benchmark/apache_http_server)
- [Mozilla SSL Configuration Generator (Apache)](https://ssl-config.mozilla.org/)
