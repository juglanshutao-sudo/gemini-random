# Monica 个人 CRM .env 零依赖安全配置审计器

- **项目编号**：`monica-env-crm-sec-auditor--gem67p1--p06`（20261231-gem-67p1 / P06）
- **分类**：C · 真实需求安全审计、协议调试与工程工具
- **入口文件**：`audit_monica.py`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目简介

面向 Laravel 开源个人 CRM 系统 Monica 的零依赖 Python .env 静态安全审计 CLI，检测 APP_DEBUG、弱/低熵 base64 APP_KEY、非生产 APP_ENV、HTTP APP_URL、开放注册、弱 DB 密码与远程 DB 缺 TLS、不安全 Session Cookie、通配符代理、明文 SMTP 及公开统计 API 等 12 项风险。

## 真实需求证据

Monica 存储个人联系人、生日、日记与私密往来记录，社区自托管部署高频出现 APP_DEBUG=true、默认 ChangeMe APP_KEY、APP_DISABLE_SIGNUP=false 开放注册及远程数据库未强制 TLS 等严重误配，需离线一键体检工具。

## 实测验证指标

- `--self-test` 通过：`insecure=12 findings, hardened=0`
- 全零 `base64:` `APP_KEY`、逗号分隔 `APP_TRUSTED_PROXIES` 与非白名单 `MAIL_ENCRYPTION` 回归测试全过

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,056 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 PASS_WITH_MINOR：建议为 base64: APP_KEY 增加字节多样性检查（len(set(raw))>=8）、按逗号拆分 APP_TRUSTED_PROXIES 检测通配符、对 DB_PASSWORD 先 strip()、将 MAIL_ENCRYPTION 收紧为白名单 {tls,ssl,starttls} 并在 MONICA-007 精确报告触发键名。
- **V3**：全部落地 5 项修复并通过 --self-test（insecure=12, hardened=0）与零字节 base64 APP_KEY、逗号分隔代理、非白名单 SMTP 回归测试。

## 权威参考资料

- [Monica HQ Official Repository & .env.example](https://github.com/monicahq/monica)
- [Laravel Official Documentation — Configuration & Security](https://laravel.com/docs/11.x/configuration)
- [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
