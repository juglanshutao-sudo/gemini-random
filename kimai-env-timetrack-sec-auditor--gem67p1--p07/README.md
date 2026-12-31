# Kimai 工时追踪系统 .env 零依赖安全审计器

- **项目编号**：`kimai-env-timetrack-sec-auditor--gem67p1--p07`（20261231-gem-67p1 / P07）
- **分类**：C · 真实需求安全审计、协议调试与工程工具
- **入口文件**：`audit_kimai.py`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目简介

面向 Symfony 开源工时与计费系统 Kimai 的零依赖 Python .env/.env.local 安全审计 CLI，检测 APP_ENV=dev/APP_DEBUG、默认 APP_SECRET、DATABASE_URL 弱口令与多参数 sslmode TLS 缺失、通配符 TRUSTED_PROXIES/TRUSTED_HOSTS、明文或跳过校验证书的 MAILER_DSN、宽泛 CORS、弱 Cookie 及残留 ADMINPASS。

## 真实需求证据

Kimai 广泛用于咨询与研发团队工时计费，Docker 部署中常见残留初始 ADMINPASS、使用示例 APP_SECRET、通配符 TRUSTED_HOSTS 引发 Host 头注入以及 MAILER_DSN 关闭 verify_peer 风险，需标准化配置审计工具。

## 实测验证指标

- `--self-test` 通过：`insecure=10 findings, hardened=0`
- 多 `sslmode` 参数、`::/0` 代理及远程 `smtp://:587` 回归测试全过

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,056 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 PASS_WITH_MINOR：建议检查 DATABASE_URL 中所有重复 sslmode 参数、按逗号拆分 TRUSTED_PROXIES 并覆盖 ::/0、对任意端口的远程明文 smtp:// 告警，并在 KIMAI-008 报告精确触发键名。
- **V3**：全部落地 4 项修复并通过 --self-test（insecure=10, hardened=0）与重复 sslmode、::/0 代理、587 端口明文 smtp:// 回归测试。

## 权威参考资料

- [Kimai Official Repository & Production Installation Guide](https://github.com/kimai/kimai)
- [Symfony Security & Trusted Proxies Documentation](https://symfony.com/doc/current/deployment/proxies.html)
- [OWASP Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html)
