# Kutt 自托管短链服务 .env 静态安全配置审计器

- **项目编号**: `kutt-env-shortener-sec-auditor--gem79b4--p07`
- **所属批次**: `20270101-gem-79b4` (`P07`, 类别 `C`)
- **探索研发**: 否 | **真实需求证据**: 是 | **独立评审数**: 1

## 项目简介
零依赖 Python Kutt .env 静态安全配置审计器（KUT-001~008），覆盖低熵 JWT 密钥、匿名建链、公开注册、数据库与邮件 TLS、限流与 Redis 防护检查。

## 真实需求证据
自托管短链平台（Kutt）若未关闭匿名建链（DISALLOW_ANONYMOUS_LINKS）、未启用限流与 Redis 或使用弱/低熵 JWT_SECRET，极易沦为钓鱼跳转中继与令牌伪造目标。

## 验证与运行方式
- 入口文件: `audit_kutt.py`
- 验证命令: `python3 audit_kutt.py --self-test`

## V2 独立评审与 V3 修复复验
Reviewer-B 审阅结论 PASS_WITH_FIX → V3 已升级 .env 解析器（支持 export 前缀、匹配引号与未加引号行尾 # 注释）并在 KUT-001 新增低熵字符集校验。

## 权威参照
- [Kutt Official Repository — .example.env Configuration](https://github.com/thedevs-network/kutt/blob/develop/.example.env)
- [OWASP Cheat Sheet — JSON Web Token (JWT) Security](https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_for_Java_Cheat_Sheet.html)
- [OWASP Unvalidated Redirects and Forwards Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Unvalidated_Redirects_and_Forwards_Cheat_Sheet.html)
