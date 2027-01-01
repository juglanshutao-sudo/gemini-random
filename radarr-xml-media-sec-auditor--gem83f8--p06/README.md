# Radarr (config.xml) 离线安全配置审计器

- **批次 / 槽位**：`20270101-gem-83f8` / `P06`
- **分类**：Cat C | **探索项目**：否 | **真实需求证据**：是 | **独立评审**：1 名
- **入口文件**：`radarr_sec_auditor.py`
- **当前状态**：已完成（V0 → V3 全周期闭环）

## 项目简介

面向 Radarr (端口 7878) config.xml 的离线安全审计工具，检测未认证电影库暴露、非回环本地免认证绕过、弱/低熵 ApiKey、明文监听、不稳定分支自动更新及 XML DTD/根节点安全，--self-test 实测不安全配置 0 分（8 项告警）、加固配置 100 分。

## 真实需求证据

Servarr 官方文档明确要求 Radarr v5+ 启用认证并警告将端口 7878 直接暴露至公网或配置 DisabledForLocalAddresses + 反向代理时可能导致的未授权电影库控制与 API 密钥泄露。

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心算法/交互界面/安全规则集并完成首轮自动化自测与基准实验。
- **V2**：组织 1 名独立评审员开展代码、实验与安全审查。
- **V3**：独立评审 Reviewer-B 检出与 P05 同源的 DTD/根节点校验缺失、低熵 ApiKey 漏报及提示文案跨应用残留 → V3 已完成 XXE/Schema 防护、非回环检测、熵校验与 Radarr 专属文案修正，--self-test 全通过（insecure=0/8 findings, hardened=100）。

## 参考资料

- [Servarr Wiki — Radarr Settings & Security](https://wiki.servarr.com/radarr/settings)
- [Radarr GitHub Repository](https://github.com/Radarr/Radarr)
- [OWASP API Security Top 10](https://owasp.org/API-Security/)
