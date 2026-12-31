# Komga 自托管漫画服务器 application.yml/.env 安全审计器

- **项目编号**：`komga-yml-comics-sec-auditor--gem61g4--p10`（批次 `20261231-gem-61g4` · 槽位 `P10`）
- **分类**：C · 自托管基础设施与协议安全审计工具
- **入口文件**：`komga_auditor.py`
- **独立评审数**：1
- **当前阶段**：V3（已完成）
- **真实需求证据**：Komga 基于 Spring Boot 构建，自托管部署中常见误将 `management.endpoints.web.exposure.include=*` 暴露至公网引发 heapdump/env 凭据泄露，或保留默认 `remember-me` 密钥与 `cors.allowed-origins=*` 导致跨站 API 滥用。

## 项目概述

离线审计自托管数字漫画服务器 Komga 的 Spring Boot `application.yml` 与 `.env`，覆盖 8 条安全规则：Spring Boot Actuator 危险端点（env/heapdump/*）暴露、弱 remember-me 密钥、CORS 通配符 `*`、OAuth2 开放自动注册、全接口绑定 0.0.0.0、错误堆栈泄露、弱数据库密码及超长 session-timeout（支持 d/h/w 与 ISO-8601 时长）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 960 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/基准验证与图表生成。
- **V2**：独立评审员 B 评定 PASS_WITH_FIXES（高优先）：发现 `load_komga_config` 仅检查首行不含 `:` 且全文含 `=` 就误判为 `.env`，当 YAML 首行是 `# 注释` 或空行且后文出现 `=` 时会错误走 dotenv 解析导致漏报；建议按首个非空非注释行判定格式、扩展 `KOMGA-008` 支持 h/w/ISO-8601 时长并增加 CLI 异常处理。
- **V3**：引入 `_looks_like_dotenv` 按首个有效配置行精确区分 YAML 与 `.env`，新增 `_parse_duration_days` 支持 `d/h/w` 与 `P90D`/`PT1000H` 等 ISO-8601 时长并完善 CLI 异常处理；新增带注释 YAML + `P90D` 回归用例全部通过。

## 权威参考资料

- [Komga Official Documentation — Configuration Options (application.yml & Env)](https://komga.org/docs/installation/configuration/)
- [Spring Boot Reference Documentation — Actuator Endpoints Security](https://docs.spring.io/spring-boot/reference/actuator/endpoints.html)
- [OWASP API Security Top 10 — Security Misconfiguration](https://owasp.org/API-Security/)
