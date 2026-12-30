# P06 — Kong API Gateway 声明式配置 (kong.yml) 安全审计器

- **项目 ID**：`kong-dbless-yaml-sec-auditor--gem33b2--p06`
- **所属批次**：`20261231-gem-33b2`
- **类别**：`C`（安全配置审计与协议合规工程工具）
- **入口文件**：`kong_auditor.py`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

面向 Kong DB-less 声明式 YAML 的静态安全审计工具，覆盖上游明文 HTTP、tls_verify: false、全局/服务/路由级 CORS 通配符+凭证、认证插件 config.anonymous 匿名绕过、顶层 routes 与 5 类消费者硬编码明文密钥（Vault 校验）。

## 真实需求证据

API 网关 GitOps 流水线（decK / Kong Ingress）频繁出现未绑定认证插件、config.anonymous 误配或 kong.yml 明文提交 jwt_secrets/keyauth_credentials 导致未授权访问的安全事故。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`kong_auditor.py`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #2 提出 3 项 MAJOR 与 2 项 MINOR：需检测路由级 CORS、认证插件 config.anonymous 匿名绕过、顶层 routes、全部 5 类消费者明文凭据，并改用 urlparse 判定回环及豁免配置 301/302/307/308 HTTPS 重定向的路由。
- **V3**：V3 全面落地上述 5 项修复并扩展加固/漏洞自测套件，复验 --self-test 2/2 PASSED。

## 权威参照

- [Kong Gateway — Declarative Configuration (DB-less Mode)](https://docs.konghq.com/gateway/latest/production/deployment-topologies/db-less-and-declarative-config/)
- [Kong Gateway — Security Best Practices & Secrets Management (Vault)](https://docs.konghq.com/gateway/latest/kong-enterprise/secrets-management/)
- [OWASP API Security Top 10 (2023)](https://owasp.org/API-Security/editions/2023/en/0x11-t10/)
