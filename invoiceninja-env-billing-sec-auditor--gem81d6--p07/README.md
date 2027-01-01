# Invoice Ninja 计费系统 .env 安全配置审计器

- **项目编号**：`invoiceninja-env-billing-sec-auditor--gem81d6--p07`
- **所属批次**：`20270101-gem-81d6`（槽位 `P07`，类别 `C`）
- **主入口**：`audit_invoiceninja_env.py`
- **独立评审数**：1
- **状态**：已完成

## 项目简介

零依赖 Python CLI 静态安全审计器，覆盖 8 条 Invoice Ninja Laravel .env 安全规则（INJ-001~008），检测 APP_DEBUG=true 堆栈凭证泄漏、非 production 环境、非 HTTPS 或残缺 APP_URL、REQUIRE_HTTPS=false、弱/缺失 256-bit APP_KEY、弱 DB_PASSWORD、通配符 TRUSTED_PROXIES 及弱 API_SECRET。

## 真实需求证据

自托管 Invoice Ninja 承载企业开票与支付网关密钥，生产环境误留 APP_DEBUG=true、弱 DB_PASSWORD ('ninja')、未生成 256-bit APP_KEY 或配置通配符 TRUSTED_PROXIES 列表，会直接导致支付令牌与客户账单数据泄露。

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：完成核心功能、规则集或 12 种子基准实验实现与首轮自测。
- **V2**：完成 1 名独立评审员代码与实验审查。
- **V3**：Reviewer-B 指出带引号行尾注释解析错误、空主机 https:// 绕过 INJ-003 及逗号列表通配符绕过 INJ-007 → V3 实现引号感知解析、强制校验 netloc 并按逗号分词检测通配符，自测与回归全过（hardened=100, insecure=0/8 findings）。

## 权威参考资料

- [Invoice Ninja v5 Official Environment Variables Reference](https://invoiceninja.github.io/en/env-vars/)
- [Laravel Official Deployment & Security Best Practices](https://laravel.com/docs/deployment)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
