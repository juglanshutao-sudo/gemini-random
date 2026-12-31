# P05 · LobeChat 自托管 AI 对话平台 (.env) 安全配置审计器

- **项目 ID**：`lobechat-env-llm-sec-auditor--gem71t5--p05`
- **所属批次**：`20261231-gem-71t5`（阶段 `V3 已完成`）
- **类别**：C · 真实需求安全配置审计、协议调试与工程工具
- **入口文件**：`audit_lobechat.py`
- **独立评审数**：1

## 项目简介

面向真实高星自托管 LLM 对话平台 LobeChat 的零外部依赖 Python .env 静态安全审计器，覆盖未鉴权 API 代理、弱/低熵 KEY_VAULTS_SECRET 与 NEXT_AUTH_SECRET、明文 HTTP、SSRF 内网放行、远程 PostgreSQL 无密码/弱 TLS（防查询串绕过）及 DEBUG 泄露。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,120 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能、自测脚本或多基线实验实现与首轮验证。
- **V2**：独立评审员 B 评 PASS_WITH_FIXES：指出 DATABASE_URL 使用子串匹配 sslmode 可被非 sslmode 参数绕过、du.port 未在 try 块内解析、远程库空密码漏报及 KEY_VAULTS_SECRET 缺少字符集熵校验。
- **V3**：改用 urllib.parse.parse_qs 严格解析 sslmode 参数，将 du.port 纳入异常捕获，补齐远程库空密码告警与 8 字符以上去重熵校验；--self-test（含绕过回归用例）100% 通过。

## 权威参照

- [LobeChat Official Documentation — Environment Variables](https://lobehub.com/docs/self-hosting/environment-variables/basic)
- [LobeChat GitHub Repository (lobehub/lobe-chat)](https://github.com/lobehub/lobe-chat)
- [OWASP Cheat Sheet Series — Secrets Management & SSRF Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
