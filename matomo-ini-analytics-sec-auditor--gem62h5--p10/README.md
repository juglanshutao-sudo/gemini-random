# Matomo config.ini.php 生产安全配置审计器

- **项目编号**：`matomo-ini-analytics-sec-auditor--gem62h5--p10`（批次 `20261231-gem-62h5` · 槽位 `P10`）
- **分类**：C · 真实需求安全配置审计与协议调试器
- **入口文件**：`audit_matomo.py`
- **探索研发**：否 ｜ **真实需求证据**：是 ｜ **独立评审数**：1

## 项目摘要

针对开源网站分析平台 Matomo 的 config.ini.php 离线安全审计 CLI，覆盖 force_ssl、trusted_hosts[]、salt 熵值、数据库密码与 SSL、Debug 开关、screen 日志输出泄露与 DEBUG 日志级别等 11 类规则。内置自测实测 secure=0、vulnerable=11。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 976 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 NEEDS_FIX：指出节头后含行内 ;/# 注释时无法识别节名、MATOMO-010（screen 日志输出）误报 log_level 行号而非 screen 所在行号、trusted_hosts[] 含端口（如 localhost:8080）时绕过非生产主机检测。
- **V3**：V3 修复全部 3 项解析与报告缺陷：支持节头行内注释、精确记录 screen 条目行号、剥离端口后再比对非生产主机；回归测试确认 MATOMO-003@L2 与 MATOMO-010@L6，--self-test 11/11 通过。

## 权威参照

- [Matomo Official Documentation — Security Best Practices](https://matomo.org/faq/how-to/faq_18254/)
- [Matomo GitHub Repository — matomo-org/matomo (global.ini.php)](https://github.com/matomo-org/matomo/blob/5.x-dev/config/global.ini.php)
- [OWASP Cheat Sheet Series — Logging & Error Handling](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)
