# Flowise (.env) LLM 工作流编排平台安全配置审计器

- **项目 ID**：`flowise-env-llm-workflow-sec-auditor--gem95s1--p10`
- **批次号**：`20270101-gem-95s1`（槽位 `P10`）
- **类别**：`C` — 安全配置审计与协议离线安全调试器
- **入口文件**：`audit_flowise.py`
- **当前阶段**：`V3`（已完成）

## 项目简介

纯离线 Python CLI 审计工具，面向 Flowise .env 执行 FL-001 至 FL-008 共 8 项安全规则审计，V3 支持 export 前缀、行内注释剥离、逗号分隔源/依赖列表拆解、显式拦截 child_process/fs/vm 危险内置模块并覆盖 postgresql/mariadb TLS 校验，自测漏洞配置 8 项/0 分，加固配置 0 项/100 分。

## 真实需求证据

自部署 Flowise AI Agent / LLM 编排服务若未配置强登录鉴权、放开 ALLOW_BUILTIN_DEP=* 或 child_process/fs/vm 危险模块、或使用通配 CORS_ORIGINS，极易在自定义 JS 节点中被远程代码执行（RCE）并窃取上游大模型 API Key。

## 独立评审与 V3 复验记录

响应独立评审 Reviewer-B：V3 增强 parse_env（export 与行内注释）、新增逗号分隔列表拆分检测通配符与 child_process/fs/vm 危险模块、扩展 FL-007 覆盖 postgresql/mariadb，自测全量通过。

## 权威参照（≥ 3 项）

- [Flowise Documentation: Environment Variables & Authentication](https://docs.flowiseai.com/configuration/environment-variables)
- [Flowise Documentation: Running Behind Reverse Proxy & Security](https://docs.flowiseai.com/configuration/authorization)
- [OWASP Top 10 for Large Language Model Applications (LLM07 / LLM08)](https://genai.owasp.org/llm-top-10/)
