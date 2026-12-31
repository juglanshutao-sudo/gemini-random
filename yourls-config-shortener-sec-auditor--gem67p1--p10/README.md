# YOURLS 短链服务 config.php / .env 零依赖安全审计器

- **项目编号**：`yourls-config-shortener-sec-auditor--gem67p1--p10`（20261231-gem-67p1 / P10）
- **分类**：C · 真实需求安全审计、协议调试与工程工具
- **入口文件**：`audit_yourls.py`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目简介

面向开源自托管短链服务 YOURLS 的零依赖 Python 配置安全审计 CLI，解析 user/config.php（遵循 PHP define() 首次定义生效语义、支持含 ); 与转义引号的字符串及 $yourls_user_passwords 数组）与 .env，检测公开后台、弱 COOKIEKEY、明文口令、DEBUG、HTTP 站点、弱 DB/root 用户、禁用哈希、默认表前缀及过长 Cookie 有效期等 10 项风险。

## 真实需求证据

YOURLS 是最流行的自托管短链平台之一，生产环境中频繁出现 YOURLS_PRIVATE=false 公开后台、保留默认 YOURLS_COOKIEKEY、在 $yourls_user_passwords 中明文存放密码及使用 root 数据库账户等高危漏洞，需离线安全体检工具。

## 实测验证指标

- `--self-test` 通过：`insecure=10 findings, hardened=0`
- 畸形 `YOURLS_COOKIE_LIFE`（`60*`/`*`/`60**2`）、重复 `define()`、含 `);` 值及短哈希回归测试全过

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,056 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 NEEDS_FIX：指出 YOURLS_COOKIE_LIFE 遇到 '60*'/'*'/'60**2' 会触发 int('') 崩溃、PHP 模式判断误命中 .env 注释、重复 define() 覆盖首定义、值含 ');' 会截断匹配、单引号未反转义及 _is_hashed_password 缺少最小长度校验。
- **V3**：彻底修复上述 6 项问题（严格数字分段校验、基于 stripped 文本判断 PHP 模式、首次 define() 保留、引号感知正则与反转义、phpass>=20/bcrypt>=50 长度校验），通过 --self-test（insecure=10, hardened=0）及全部 6 项回归测试。

## 权威参考资料

- [YOURLS Official Repository & user/config-sample.php](https://github.com/YOURLS/YOURLS)
- [YOURLS Official Security & Password Hashing Documentation](https://yourls.org/docs/guide/essentials/username-passwords)
- [OWASP Password Storage & Cookie Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
