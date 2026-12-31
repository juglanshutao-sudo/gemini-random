# Grocy 自托管 ERP config.php / .env 零依赖安全审计器

- **项目编号**：`grocy-config-erp-sec-auditor--gem67p1--p05`（20261231-gem-67p1 / P05）
- **分类**：C · 真实需求安全审计、协议调试与工程工具
- **入口文件**：`audit_grocy.py`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目简介

面向开源家庭/小型企业 ERP 系统 Grocy 的零依赖 Python 安全配置审计器，同时解析 PHP data/config.php（支持注释剥离）与 Docker .env，覆盖无鉴权（GROCY-001）、DemoUserAuthMiddleware（GROCY-002）、非生产模式、明文/无协议 BASE_URL、反向代理头伪造、默认 ADMIN 权限与明文 LDAP 等 10 条规则。

## 真实需求证据

自托管 ERP 系统 Grocy 在家庭服务器与中小企业内网 Docker 部署中常因 DISABLE_AUTH=true、误用 DemoUserAuthMiddleware、未启用 REVERSE_PROXY_AUTH_USE_ENV 或默认赋予 ADMIN 权限导致库存与财务数据暴露，亟需部署前离线审计 CLI。

## 实测验证指标

- `--self-test` 通过：`insecure=8 findings, proxy=1, hardened=0`
- 词边界 `\bADMIN\b`、无协议 `BASE_URL`、大小写不敏感 `DemoUserAuthMiddleware` 回归测试全过

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,056 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 PASS_WITH_MINOR：建议 GROCY-006 改用词边界正则 \bADMIN\b 防止误报 READ_ADMINISTRATION、GROCY-002 改为大小写不敏感匹配、对无协议头 BASE_URL 告警，并避免含注释 Setting( 时回退 .env 解析。
- **V3**：全部落地 4 项修复并通过 --self-test（insecure=8, proxy=1, hardened=0）与边界回归测试。

## 权威参考资料

- [Grocy Official Repository & config-dist.php Reference](https://github.com/grocy/grocy)
- [Grocy Docker Image Environment Variable Documentation (LinuxServer.io)](https://docs.linuxserver.io/images/docker-grocy/)
- [OWASP Authentication & Reverse Proxy Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)
