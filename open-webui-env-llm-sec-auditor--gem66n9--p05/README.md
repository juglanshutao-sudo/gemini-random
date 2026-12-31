# Open WebUI .env 自托管 LLM 平台零依赖安全审计器

- **项目编号**：`P05` (`open-webui-env-llm-sec-auditor--gem66n9--p05`)
- **所属批次**：`20261231-gem-66n9`
- **分类**：C · 真实需求安全审计、协议调试与工程工具
- **入口文件**：`audit_open_webui.py`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

面向开源自托管 AI 对话平台 Open WebUI 的零依赖 Python .env 静态安全审计 CLI，覆盖无鉴权暴露（OWUI-001）、弱/低熵 JWT 密钥（OWUI-002）、开放注册管理员提权（OWUI-003）、通配符 CORS（OWUI-004）、Cookie 安全标记与明文上游端点等 8 类规则，支持 JSON 输出与 --self-test。

## 真实需求证据

自托管 LLM 前端 Open WebUI 在开源社区与企业内网部署中频繁出现 WEBUI_AUTH=false 无鉴权暴露、弱 WEBUI_SECRET_KEY、ENABLE_SIGNUP=true 配合 DEFAULT_USER_ROLE=admin 提权及 CORS_ALLOW_ORIGIN=* 通配符等高危误配，亟需离线零依赖部署前 .env 安全体检工具。

## 迭代与独立评审记录

- **V0**：完成历史 1,040 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/验证脚本或 12 种子多基线实验。
- **V2**：独立评审员 B 评 PASS_WITH_MINOR_FIXES：建议 OWUI-004 对分号分隔 CORS 做 strip 处理、OWUI-002 增加字符熵检测、从 LOOPBACK_HOSTS 移除 0.0.0.0。
- **V3**：已全部落地评审员 B 的 3 项加固：移除 0.0.0.0 环回豁免、OWUI-002 增加 len(set(secret))<8 低熵检测、OWUI-004 改用分号拆分 strip 精确匹配，复跑 --self-test 通过（vuln=8, hardened=0）。

## 权威参照（≥3）

- [Open WebUI Official Repository & Environment Configuration Docs](https://github.com/open-webui/open-webui)
- [Open WebUI Documentation — Environment Variables Reference](https://docs.openwebui.com/getting-started/env-configuration/)
- [OWASP LLM & Web Application Security Cheat Sheet Series](https://cheatsheetseries.owasp.org/)
