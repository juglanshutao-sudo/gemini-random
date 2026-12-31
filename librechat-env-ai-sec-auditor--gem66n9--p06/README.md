# LibreChat .env 多模型 AI 网关零依赖安全审计器

- **项目编号**：`P06` (`librechat-env-ai-sec-auditor--gem66n9--p06`)
- **所属批次**：`20261231-gem-66n9`
- **分类**：C · 真实需求安全审计、协议调试与工程工具
- **入口文件**：`audit_librechat.py`
- **当前阶段**：`V3`（已完成，独立评审数：1）

## 项目简介

面向 LibreChat 自托管部署的零依赖 Python .env 静态安全审计 CLI，检测官方公开示例默认值泄露（CREDS_KEY/CREDS_IV/JWT_SECRET/JWT_REFRESH_SECRET）、JWT 密钥复用、开放注册与免验证登录、远程无凭据/无 TLS MongoDB URI 及低熵 MeiliSearch 密钥等 11 项规则。

## 真实需求证据

开源多模型对话平台 LibreChat 官方 .env.example 包含公开的 CREDS_KEY、CREDS_IV、JWT_SECRET、MEILI_MASTER_KEY 示例值，大量自托管实例未替换默认值或直接暴露无鉴权/无 TLS 的 MongoDB 与 MeiliSearch，亟需离线零依赖部署前配置审计器。

## 迭代与独立评审记录

- **V0**：完成历史 1,040 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/验证脚本或 12 种子多基线实验。
- **V2**：独立评审员 B 评 PASS_WITH_MINOR_FIXES：建议 LC-004 独立触发不被 ALLOW_UNVERIFIED_EMAIL_LOGIN 抑制、LC-005 补齐密码缺失与非环回 TLS 检查、LC-006 增加低熵检测。
- **V3**：已修复 LC-004 独立触发逻辑、LC-005 远程 MongoDB 用户名/密码及 tls=true/ssl=true 校验、LC-006 低熵检测，复跑 --self-test 通过（vuln=11, hardened=0）。

## 权威参照（≥3）

- [LibreChat Official GitHub Repository & .env.example](https://github.com/danny-avila/LibreChat)
- [LibreChat Documentation — Environment Variables & Security](https://www.librechat.ai/docs/configuration/dotenv)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
