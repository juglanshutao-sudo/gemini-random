# P06 · Lemmy lemmy.hjson 联邦社区安全配置离线审计器

- **项目 ID**：`lemmy-hjson-fediverse-sec-auditor--gem69r3--p06`
- **所属批次**：`20261231-gem-69r3`（阶段 `V3` · 状态 `已完成`）
- **分类**：C · 自托管安全配置审计与协议防御工具
- **入口文件**：`lemmy_auditor.py`
- **独立评审人数**：1
- **真实需求证据**：是（面向生产自托管配置/协议安全审计高频痛点）

## 简介

面向 Fediverse 联邦社区 Lemmy 自托管管理员的离线 lemmy.hjson / JSON 安全审计 CLI，支持 //、# 与 /* */ 注释剥离及单行/多行 HJSON 回退解析，覆盖 LMY-01..LMY-09（TLS、数据库口令、pictrs API 密钥、SMTP 明文、本地 hostname、硬编码 setup 口令、注册速率限制、通配监听与验证码）。

## 迭代与独立评审记录

- **V0**：完成历史 1,088 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 指出 4 项问题：rate_limit.register 为非整数字符串时 int() 会抛出未捕获异常崩溃；回退解析器不支持单行内联对象 section: { k: v }；LMY-08 漏检 IPv6 通配 ::；LMY-02 未检出 database 块中空口令。
- **V3**：为 rate_limit.register 增加 try/except 容错并报告非整型配置；回退解析器支持单行内联对象；LMY-08 覆盖 0.0.0.0 与 ::；LMY-02 检出 database 块空密码与弱密码；自测 9/9 检出且安全配置 100 分通过。

## 参考资料

- [Lemmy Official Documentation — Configuration (lemmy.hjson)](https://join-lemmy.org/docs/administration/configuration.html)
- [OWASP Cheat Sheet Series — Secrets Management & TLS Transport](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
- [HJSON Specification — Human JSON Syntax](https://hjson.github.io/)
