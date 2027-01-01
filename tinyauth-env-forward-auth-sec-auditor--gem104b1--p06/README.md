# Tinyauth (.env) Forward-Auth 网关配置安全审计器

- **项目 ID**：`tinyauth-env-forward-auth-sec-auditor--gem104b1--p06`
- **批次 / 槽位**：`20270102-gem-104b1` / `P06`
- **分类**：C · 安全配置审计与协议调试
- **入口文件**：`audit_tinyauth.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：1

## 项目简介

覆盖 TA-001 至 TA-010 共 10 项 Tinyauth Forward-Auth 安全基线规则；V3 修复 Docker Compose 中 $$ 转义 bcrypt 哈希（$$2a$$10$$...）误报 CRITICAL 的重大缺陷，以及逗号纯空白 OAUTH_WHITELIST（' , '）绕过漏洞，并补充回归自测。

## 真实需求证据

自托管反向代理 Forward-Auth 网关 Tinyauth 在 Traefik/Caddy 部署中常因 Docker Compose $$ bcrypt 转义、明文 USERS、缺失或通配符 OAUTH_WHITELIST、COOKIE_SECURE=false 与禁用登录重试限制引发认证绕过。

## V0–V3 迭代与评审修复记录

- **V0**：完成全历史 1,648 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**：完成核心源码、自动化校验脚本与基准实验。
- **V2 独立评审**：独立评审 B（MAJOR_FIX）：指出 TA-004 提示用户用 Docker Compose $$ 转义却在正则校验时直接误报 $$2a$$10$$... 为 CRITICAL，且 TA-005 对 ' , ' 空白逗号白名单存在绕过。
- **V3 修复与复验**：在 TA-004 先将 $$ 归一为 $ 再验证标准 bcrypt 格式，在 TA-005 按逗号切分清洗非空项检查，并新增 Compose $$ 与空白逗号白名单回归测试（全部 PASS，安全基线 100/100）。

## 权威参照（≥3）

- [Tinyauth Official Documentation — Configuration & Users](https://tinyauth.app/docs/reference/configuration/)
- [Docker Compose — Interpolation & $$ Escaping Specification](https://docs.docker.com/reference/compose-file/interpolation/)
- [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
