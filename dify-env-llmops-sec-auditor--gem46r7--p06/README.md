# Dify 开源 LLMOps 平台 .env 生产安全配置审计器

- **项目编号**：`dify-env-llmops-sec-auditor--gem46r7--p06`（批次 `20261231-gem-46r7` · 槽位 `P06`）
- **分类**：C · 真实运维安全配置审计器与 Web 协议调试器
- **状态**：已完成（V0–V3，独立评审 1 份）
- **入口文件**：`audit_dify.py`

## 项目概述

离线检测 Dify 自托管 .env 的 7 项生产安全隐患（默认 SECRET_KEY、明文 API URL、DB/Redis 弱密与复用、DEBUG、默认 SANDBOX_API_KEY 与通配 CORS）。

## V3 独立评审修复记录

V3 移除多键检测提前 break 以完整暴露全部隐患、增加 DB/Redis 密码复用检查并清理未用导入（vuln=7, hardened=0）。

## 权威参照（References）

- [Dify Docs: Environment Variables Configuration](https://docs.dify.ai/getting-started/install-self-hosted/environments)
- [OWASP Top 10 for LLM Applications](https://owasp.org/www-project-top-10-for-large-language-model-applications/)
- [CWE-798: Use of Hard-coded Credentials](https://cwe.mitre.org/data/definitions/798.html)
