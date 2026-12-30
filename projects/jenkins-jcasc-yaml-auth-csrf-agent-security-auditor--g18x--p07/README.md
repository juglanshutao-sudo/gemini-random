# Jenkins JCasC YAML 授权策略、CSRF、Agent 协议与任意文件读取审计器

- **槽位 / 批次**: `P07` / `20261230-g18x`
- **分类**: `C` | **探索研发**: `否` | **真实需求**: `是`
- **入口**: `src/auditor.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

离线扫描 Jenkins Configuration as Code (JCasC) YAML，检测授权策略缺失或回退为 unsecured/loggedInUsersCanDoAnything、禁用 CSRF crumbIssuer、危险旧版 agentProtocols、明文密钥与潜在 arbitrary file read 风险（SECURITY-4429 / CVE-2026-136840），输出 SARIF 2.1.0。

## 核心机制

递归解析 jenkins.authorizationStrategy、securityRealm、crumbIssuer 与 remotingSecurity 等节，并对硬编码密码及未受限 ${readFile:...} 占位符进行规则校验。

## V2–V3 实测结果与验收结论

V2 红队整改后单元测试全通，精准识别 unsecured 授权策略、缺失 crumbIssuer、${readFile:...} 任意文件读风险与明文密钥。

## V2 独立对抗评审整改摘要

- 强化 JCasC 占位符表达式检测与 authorizationStrategy 回退识别，封堵大小写/引号绕过。
- 补齐旧版 Agent 协议与 CSRF 保护缺失检查，输出符合 SARIF 2.1.0 标准。

## 公开可核验需求证据

- https://www.jenkins.io/security/advisory/2026-11-25/
- https://github.com/jenkinsci/configuration-as-code-plugin/issues/2228
- https://github.com/jenkinsci/configuration-as-code-plugin/issues/2187

## 参考项目与文献

- https://plugins.jenkins.io/configuration-as-code/
- https://github.com/jenkinsci/configuration-as-code-plugin/blob/master/docs/features/secrets.adoc
- https://www.jenkins.io/doc/book/security/managing-security/
- https://www.jenkins.io/doc/book/security/csrf-protection/
