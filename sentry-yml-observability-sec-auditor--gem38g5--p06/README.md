# Self-Hosted Sentry config.yml 静态安全审计器

- **项目 ID**：`sentry-yml-observability-sec-auditor--gem38g5--p06`
- **所属批次**：`20261231-gem-38g5`（槽位 `P06`，类别 `C` — 真实运维安全审计与协议调试工具）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`audit_sentry.py`
- **独立评审**：1 名独立只读评审员

## 项目简介
静态扫描自托管 Sentry config.yml，核查 system.secret-key 硬编码、非 HTTPS url-prefix、开放自助注册、SMTP 明文传输、对象存储/Redis 明文凭据及非回环明文 internal-url-prefix 等 7 项风险。

## 真实需求证据
自托管 Sentry 聚合全栈异常堆栈与用户请求上下文，明文 secret-key 与开放注册会导致敏感日志泄露与未授权访问。

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 1 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：V2 独立评审发现 SNT-NET-01 子串匹配可被 http://127.0.0.1.evil.com 绕过、引号键漏检及双反斜杠注释解析缺陷（MAJOR）；V3 改用 urllib.parse.urlparse 精确主机名校验、支持引号键去引号与转义对解析，自测通过（insecure=7, hardened=0）。

## 权威参照
- [Sentry Self-Hosted Docs — Configuration (config.yml)](https://develop.sentry.dev/self-hosted/configuration/)
- [Sentry Self-Hosted Docs — Security & HTTPS](https://develop.sentry.dev/self-hosted/)
- [OWASP Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html)
