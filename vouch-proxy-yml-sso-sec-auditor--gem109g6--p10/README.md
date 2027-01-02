# Vouch Proxy (config.yml) Nginx SSO 认证代理离线安全审计器

- **项目 ID**: `vouch-proxy-yml-sso-sec-auditor--gem109g6--p10`
- **批次 / 槽位**: `20270102-gem-109g6` / `P10`
- **类别**: `C` (自托管与协议安全审计)
- **入口文件**: `audit_vouch.py`
- **独立评审人数**: `1`
- **当前阶段**: `V3 (已完成)`

## 项目概述

面向 Nginx `auth_request` SSO 组件 Vouch Proxy 的 `config.yml` 离线安全审计器（9 条规则 VP-001~VP-009），覆盖 testing 调试模式、allowAllUsers 越权、弱 JWT 密钥、禁用的 Cookie Secure/HttpOnly、publicAccess 放行、0.0.0.0/:: 无 TLS 暴露、弱 OAuth client_secret 及缺失访问范围限制。

## 真实需求证据

Vouch Proxy 生产部署常见问题与安全文档明确指出：误开 vouch.testing/allowAllUsers/publicAccess、关闭 cookie.secure/httpOnly 或未配置 domains/whiteList/team/org 会直接导致内网受保护应用失去 SSO 访问控制。

## V0—V3 迭代记录

- **V0**: 完成全历史 1,728 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**: 实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**: 组织 1 名独立只读子智能体评审，逐行核查算法保真度、安全边界与统计严谨性。
- **V3**: 应用独立评审修复：完善引号转义与制表符缩进处理，新增 YAML 内联流列表（domains: [a, b]）解析，补充 vouch.team/org 作用域识别、IPv6 :: 监听检测与 VP-009 专项自测断言。

## 权威参照

- [Vouch Proxy GitHub Repository & Config Reference](https://github.com/vouch/vouch-proxy)
- [Nginx ngx_http_auth_request_module Documentation](https://nginx.org/en/docs/http/ngx_http_auth_request_module.html)
- [OWASP JSON Web Token Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_for_Java_Cheat_Sheet.html)
