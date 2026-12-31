# Stirling-PDF 自托管文档服务 .env 安全配置审计器

- **项目 ID**：`stirling-pdf-env-sec-auditor--gem59e2--p05`
- **所属批次**：`20261231-gem-59e2`（P05）
- **分类**：C · 自托管配置与前端安全离线审计工具
- **入口文件**：`audit_stirling_pdf.py`
- **阶段状态**：`V3`（已完成）

## 简介与实测结果

零依赖 Python CLI，离线审计 Stirling-PDF 自托管 `.env` 安全配置（11 条规则 `SPDF-001`~`SPDF-011`），覆盖登录开关组合、初始管理员弱口令、CSRF 禁用、OAuth2 密钥与明文 Issuer、自定义 HTML 注入面、登录锁定阈值、外部明文 HTTP 重定向与指标暴露。

## 真实需求证据

Stirling-PDF 官方安全文档及 GitHub Issues 中大量自托管用户在公网部署时默认未同时启用 `DOCKER_ENABLE_SECURITY=true` 与 `SECURITY_ENABLELOGIN=true`，或沿用初始默认口令、禁用 CSRF，导致匿名访客可直接调用 LibreOffice/OCR 转换引擎与服务器文件处理接口。

## 迭代记录（V0–V3）

- **V0**：完成历史 928 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：独立评审员 B 审核 PASS_WITH_FIXES：指出 `DOCKER_ENABLE_SECURITY=true` 且 `SECURITY_ENABLELOGIN=false` 时 `or` 逻辑会漏报 `SPDF-001`、`0.0.0.0` 不应豁免本地主机检查、且 `SYSTEM_ROOTURIPATH` 与 `SECURITY_OAUTH2_CLIENT_REDIRECTURI` 应独立审计。
- **V3**：修复 `SPDF-001` 双开关联合判定、将 `0.0.0.0` 移出 `is_local_host()`、增加 URL scheme/hostname 校验并将两个 URL 配置项改为独立循环审计；复跑 `--self-test` 全通过（bad_findings=8, ok_score=100）。

## 权威参照（≥ 3 项）

- [Stirling-PDF Docs — Configuration & Security Settings](https://docs.stirlingpdf.com/Configuration/System%20and%20Security)
- [Stirling-PDF GitHub Repository — Security & OAuth2 Guide](https://github.com/Stirling-Tools/Stirling-PDF)
- [OWASP Docker Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html)
