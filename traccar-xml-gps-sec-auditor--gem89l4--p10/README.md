# Traccar GPS 车队追踪平台 `traccar.xml` 离线安全配置审计器

- **项目编号**：`traccar-xml-gps-sec-auditor--gem89l4--p10`（Batch `20270101-gem-89l4` / 槽位 `P10`）
- **类别**：C — 离线安全配置审计与协议调试工具
- **当前阶段**：`V3`（已完成，独立评审：1 名）
- **入口文件**：`auditor.py`

## 概述
面向自托管 Traccar GPS 追踪服务器的零依赖离线 `traccar.xml` 安全配置审计 CLI，覆盖 TRC-001 至 TRC-007（数据库空/弱密码、JDBC TLS 禁用、通配符 web.origin、开放注册、GPS 敏感日志、H2 控制台暴露及公网会话超时缺失）。V3 增加 DOCTYPE/ENTITY 防 XXE/亿笑 DoS 拦截、ParseError 捕获、sslmode=disable/verifyServerCertificate=false 及 [::]/sessionTimeout<=0 检测。

## 迭代记录（V0 → V3）
- **V0**：完成历史 1,408 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成核心实现与可复现验证脚本运行。
- **V2**：组织 1 名独立只读子智能体评审。
- **V3**：根据独立评审意见，在 parse_traccar_xml() 前置拒绝 DOCTYPE/ENTITY 声明并捕获 ET.ParseError 返回 TRC-000，补充空 database.password、PostgreSQL sslmode=disable/verifyServerCertificate=false 以及 IPv6 [::] 与 <=0 会话超时检测。

## 参考资料
- [Traccar Official Documentation — Configuration File (traccar.xml)](https://www.traccar.org/configuration-file/)
- [Traccar Official Documentation — Securing Server Deployments](https://www.traccar.org/secure-connection/)
- [OWASP XML External Entity (XXE) Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/XML_External_Entity_Prevention_Cheat_Sheet.html)
