# Glances (glances.conf) 系统监控服务离线安全配置审计器

- **项目编号**：`glances-conf-monitor-sec-auditor--gem96t2--p06`
- **所属批次**：`20270101-gem-96t2` (`gem96t2` · `P06`)
- **类别**：`C` — 真实安全配置审计与协议离线调试器
- **入口文件**：`audit_glances.py`
- **阶段与状态**：`V3` · `已完成`
- **独立评审人数**：`1` 名

## 项目概述

面向 nicolargo/glances 监控代理 glances.conf 的零依赖离线安全审计器：覆盖 8 条规则（GL-001~GL-008），检测 [passwords] 明文/伪哈希密码、全网卡绑定、CORS 通配符、外发版本遥测、导出器明文凭证/HTTP、AMP 命令注入元字符及关闭 TLS 证书校验，含非法 INI 异常保护。

## V0–V3 迭代记录

- **V0**：完成全历史 1,520 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验并生成初始图表。
- **V2**：组织 3 名独立只读子智能体评审，逐行核查算法保真度、安全边界与实验统计严谨性。
- **V3**：响应独立评审 Reviewer-B（PASS_WITH_SUGGESTIONS）：增加 configparser.Error 异常保护、严格校验 PBKDF2/Argon2/bcrypt 哈希前缀（防止 $notahash 绕过）、支持 [::] 与 ssl_verify=0/no/off 及重定向元字符检测，自测 8/8 规则全命中、0 误报。

## 真实权威参照

- [Glances Official Docs: Configuration File (glances.conf)](https://glances.readthedocs.io/en/latest/config.html)
- [Glances Official Docs: Web & RESTful API Security](https://glances.readthedocs.io/en/latest/api.html)
- [CIS Benchmark & OWASP Server Security Hardening Guide](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html)
