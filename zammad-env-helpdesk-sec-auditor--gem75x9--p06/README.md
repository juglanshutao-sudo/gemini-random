# Zammad 自托管工单系统 (.env) 离线安全配置审计器

- **项目编号**：`zammad-env-helpdesk-sec-auditor--gem75x9--p06`（Batch `20270101-gem-75x9` / `P06`）
- **类别**：C · 自托管配置与协议离线安全审计工具
- **入口文件**：`audit_zammad.py`
- **独立评审**：1 名独立评审员已完成审阅并复验通过（V3）

## 项目简介

针对 Zammad Docker Compose / .env 的离线安全审计 CLI，覆盖弱 PostgreSQL 密码、Redis URL 内嵌弱口令、低熵 SECRET_KEY_BASE、非 production RAILS_ENV、明文 HTTP_TYPE、Nginx 0.0.0.0/[::]/裸端口公网暴露及未开启 Elasticsearch 安全认证等 11 项规则。

## 真实需求证据

Zammad 作为企业级开源客服工单系统，通过 Docker Compose 部署时极易遗留默认 Postgres/Redis 凭据、未加密 HTTP_TYPE 或公网裸露 Nginx 与无认证 Elasticsearch 端口，威胁客户工单与 PII 数据安全。

## V0–V3 迭代记录

- **V0**：完成历史 1,184 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 NEEDS_FIX：指出 ZM-002 对 REDIS_URL 仅检查非空密码未校验强度、ZM-006 未覆盖 `[::]:` 与任意裸端口、ZM-007 未对未显式设置 ELASTICSEARCH_XPACK_SECURITY_ENABLED 告警。
- **V3**：将目录规范移至仓库根目录；ZM-002 提取并校核 REDIS_URL 口令强度，ZM-006 覆盖 `[::]:` 与全部纯数字裸端口，ZM-007 对非 true 或弱密码统一告警；自测（vulnerable=11, hardened=0）与边界回归全部通过。

## 权威参考资料

- [Zammad Documentation — Docker Compose Environment Variables](https://docs.zammad.org/en/latest/install/docker-compose/environment.html)
- [Zammad Security Advisories](https://zammad.com/en/advisories)
- [CIS Docker Benchmark & OWASP Secrets Management](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
