# Sonarr (config.xml) 离线安全配置审计器

- **批次 / 槽位**：`20270101-gem-83f8` / `P05`
- **分类**：Cat C | **探索项目**：否 | **真实需求证据**：是 | **独立评审**：1 名
- **入口文件**：`sonarr_sec_auditor.py`
- **当前状态**：已完成（V0 → V3 全周期闭环）

## 项目简介

面向 Sonarr (端口 8989) config.xml 的零依赖离线安全配置审计工具，覆盖认证缺失、非回环地址 DisabledForLocalAddresses 绕过、低熵/弱 ApiKey、明文全网卡监听、SSL 证书空口令、trace/debug 密钥泄露与 XXE/DTD 拒绝等 12 项规则，--self-test 实测不安全配置 0 分（8 项告警）、加固配置 100 分。

## 真实需求证据

自托管媒体服务器社区（Servarr Wiki / Sonarr v4 认证强制变更公告及 Reddit r/selfhosted 暴露实例安全事件）持续报告 config.xml 中 AuthenticationMethod=None、BindAddress=* 与 DisabledForLocalAddresses 在 Docker 桥接网络下绕过认证的真实风险。

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心算法/交互界面/安全规则集并完成首轮自动化自测与基准实验。
- **V2**：组织 1 名独立评审员开展代码、实验与安全审查。
- **V3**：独立评审 Reviewer-B 检出 XXE/DTD 缺防、根节点未校验、低熵 32 位 ApiKey（如 'a'*32）漏报及非回环 IP+DisabledForLocalAddresses 漏报 → V3 已增加 XML-001/XML-002 拒绝规则、十六进制+唯一字符熵校验与全非回环主机检测，--self-test 全通过（insecure=0/8 findings, hardened=100）。

## 参考资料

- [Servarr Wiki — Sonarr Settings & Authentication](https://wiki.servarr.com/sonarr/settings)
- [Sonarr GitHub Repository](https://github.com/Sonarr/Sonarr)
- [OWASP XML External Entity (XXE) Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/XML_External_Entity_Prevention_Cheat_Sheet.html)
