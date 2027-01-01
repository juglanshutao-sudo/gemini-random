# Prowlarr (config.xml) 索引器离线安全配置审计器

- **批次 / 槽位**：`20270101-gem-83f8` / `P07`
- **分类**：Cat C | **探索项目**：否 | **真实需求证据**：是 | **独立评审**：1 名
- **入口文件**：`prowlarr_sec_auditor.py`
- **当前状态**：已完成（V0 → V3 全周期闭环）

## 项目简介

面向 Prowlarr (端口 9696) 索引器管理器 config.xml 的离线安全配置审计器，重点防护上游索引器凭证与 *arr 同步 API Key 泄露，涵盖认证、非回环监听、ApiKey 熵、日志级别及 XML XXE 防护，--self-test 实测不安全配置 0 分（8 项告警）、加固配置 100 分。

## 真实需求证据

Prowlarr 集中保存全部上游索引器凭证与下游 *arr 同步 API Key，社区多次反馈其 9696 端口未加认证或开启 trace 日志导致索引器密钥泄露的高危运维问题。

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心算法/交互界面/安全规则集并完成首轮自动化自测与基准实验。
- **V2**：组织 1 名独立评审员开展代码、实验与安全审查。
- **V3**：独立评审 Reviewer-B 检出 XML 安全校验、非回环 DisabledForLocalAddresses、ApiKey 熵检测与专属提示文案问题 → V3 已全面加固并通过 --self-test（insecure=0/8 findings, hardened=100）。

## 参考资料

- [Servarr Wiki — Prowlarr Settings & Authentication](https://wiki.servarr.com/prowlarr/settings)
- [Prowlarr GitHub Repository](https://github.com/Prowlarr/Prowlarr)
- [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)
