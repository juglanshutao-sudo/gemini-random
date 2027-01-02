# Wallos 自托管订阅管理系统 .env 离线安全审计器

- **项目 ID**: `wallos-env-subscription-sec-auditor--gem114m1--p07`
- **所属批次**: `20270102-gem-114m1`（槽位 `P07`）
- **分类**: C. 安全配置审计与协议调试工具
- **当前状态**: 已完成（`V3`，独立评审 1 份）

## 简介与核心验证

面向 Wallos 个人财务与订阅追踪系统的 .env / Docker 环境变量离线审计工具，核查明文 APP_URL、DEBUG 开启、开放注册、公网绑定、OIDC 非 HTTPS 签发者、弱 OIDC/API/SMTP 凭据及缺失 TZ 时区设置。

## 真实需求证据

真实自托管需求：Wallos 记录个人银行卡/订阅账单及 OIDC/SMTP 凭据，自托管部署常见明文 APP_URL、开放注册未关闭与弱凭据风险。

## 运行与验证

```bash
python3 audit_wallos.py --self-test
```

## V0–V3 迭代记录

- **V0**: 完成历史 1,808 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**: 完成核心源码、自测验证脚本及探索实验图表。
- **V2**: 完成 1 名独立只读子智能体评审。
- **V3**: 依据独立评审 #2 意见，升级弱密钥校验为子串+字符熵检测、收紧 WAL-001 强制 HTTPS（仅豁免回环）、修正成对引号剥离并补齐 CLI 退出码策略，自测 8/8 规则全通过。

## 权威参照

- [Wallos Official GitHub Repository & Docker Deployment Guide](https://github.com/ellite/Wallos)
- [OpenID Connect Core 1.0 Specification — Issuer & TLS Requirements](https://openid.net/specs/openid-connect-core-1_0.html)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
