# P06 · Homebox 自托管资产清单 (.env) 离线安全审计器

- **项目 ID**：`homebox-env-inventory-sec-auditor--gem74w8--p06`
- **所属批次**：`20270101-gem-74w8`（`gem74w8`）
- **分类**：C · 自托管配置与协议离线安全审计工具
- **状态**：已完成（V3）
- **独立评审人数**：1 名
- **入口文件**：`audit_homebox.py`
## 项目简介

针对开源家庭/团队资产管理系统 Homebox 的离线 .env 安全审计 CLI，检测开放公网注册、非生产模式、远程 PostgreSQL 弱口令/无密码与缺失严格 sslmode（基于 parse_qs 精确解析）、OIDC 明文/空 Issuer 与弱 Client Secret、超大上传 DoS 限制等规则。

## 真实需求证据

Homebox 自托管部署中默认开放注册且常配合外置 PostgreSQL 与 OIDC 使用；运维人员易遗漏关闭 HBOX_OPTIONS_ALLOW_REGISTRATION 或在远端数据库 URL 中忽略 sslmode=require 与强密钥。

## V0–V3 迭代与独立评审记录

1. **V0**：完成历史 1,168 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值验证/12 种子基准实验。
3. **V2（独立评审）**：独立评审员 B 评 PASS_WITH_MINOR：指出 PostgreSQL 协议大小写未归一化、sslmode 采用子串检查易被其他参数绕过、远程无密码连接未告警，且启用 OIDC 但 HBOX_OIDC_ISSUER_URL 为空时漏报。
4. **V3（修复与复验）**：改用小写的 scheme 判定与 urllib.parse.parse_qs 严格解析 sslmode，补齐远程无密码 DB 告警与 OIDC 空 Issuer 告警，并同步升级 parse_env，自测与边界回归全部通过（insecure=8, hardened=0）。

## 运行方式

运行 `python3 audit_homebox.py --self-test` 或 `python3 audit_homebox.py path/to/.env --json`。

## 权威参考资料

- [Homebox Official Documentation — Configure](https://homebox.software/en/configure-homebox/)
- [Sys-Admins Homebox GitHub Repository](https://github.com/sysadminsmedia/homebox)
- [PostgreSQL Docs — SSL Support (sslmode)](https://www.postgresql.org/docs/current/libpq-ssl.html)
