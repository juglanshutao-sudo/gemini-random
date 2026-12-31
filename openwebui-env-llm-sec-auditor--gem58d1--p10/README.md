# Open WebUI 自托管大模型前端 .env 安全审计器

- **项目 ID**：`openwebui-env-llm-sec-auditor--gem58d1--p10`
- **所属批次**：`20261231-gem-58d1`（槽位 `P10`）
- **分类**：C · 自托管配置与前端安全离线审计工具
- **入口文件**：`audit_openwebui.py`
- **当前阶段**：`V3`（已完成）｜**独立评审人次**：`1`

## 项目简介

零依赖 Python CLI，离线审计 Open WebUI 自托管 `.env` 配置（7 条规则 `OW-001`~`OW-007`），检测关闭认证、弱/默认 `WEBUI_SECRET_KEY`、开放公网注册、通配 `CORS_ALLOW_ORIGIN`、非回环明文 HTTP LLM API 端点、社区分享外泄与高危代码执行配置，具备畸形 IPv6 URL 容错保护。

## 真实需求证据

Open WebUI 官方文档与社区安全议题频繁指出，自托管实例若未更换 `WEBUI_SECRET_KEY`、开启 `ENABLE_SIGNUP=true` 或通过明文 HTTP 连接远程 Ollama/OpenAI 端点，将导致会话伪造、提示词泄露与算力滥用。

## 实测与验收结果

- `python3 audit_openwebui.py --self-test` 输出 `insecure_findings=7, secure_findings=0`；畸形 IPv6 API URL 回归零崩溃 PASS。

## 迭代记录（V0 → V3）

- **V0**：完成历史 912 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 审核 WARN：`--self-test` 通过（7/0），但 `urlparse(raw_url)` 未捕获 `ValueError`，畸形 IPv6 API URL 会导致未捕获异常。
- **V3**：采纳评审员 B 意见：为 `urlparse(raw_url)` 增加 `try/except ValueError` 防护；复跑 `--self-test`（7/0）与畸形 IPv6 回归测试全通过。

## 权威参照（≥ 3 项）

- [Open WebUI Docs — Environment Variable Configuration](https://docs.openwebui.com/getting-started/env-configuration/)
- [Open WebUI Docs — Security & Authentication](https://docs.openwebui.com/features/auth/)
- [OWASP Top 10 for Large Language Model Applications](https://owasp.org/www-project-top-10-for-large-language-model-applications/)
