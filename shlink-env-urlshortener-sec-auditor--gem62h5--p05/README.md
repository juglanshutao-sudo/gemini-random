# Shlink 短链服务 .env 生产安全配置审计器

- **项目编号**：`shlink-env-urlshortener-sec-auditor--gem62h5--p05`（批次 `20261231-gem-62h5` · 槽位 `P05`）
- **分类**：C · 真实需求安全配置审计与协议调试器
- **入口文件**：`audit_shlink.py`
- **探索研发**：否 ｜ **真实需求证据**：是 ｜ **独立评审数**：1

## 项目摘要

针对自托管短链引擎 Shlink 的离线 .env 安全配置审计 CLI，覆盖强制 HTTPS、弱 API/数据库密码、远程数据库/Redis 加密与认证、CORS 通配符、IP 匿名化等 12 类规则。内置自测实测 secure=0 findings (score=100)、vulnerable=12 findings (score=0)、malformed_uri=handled。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 976 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 PASS_WITH_MINOR：建议移除 is_remote_host 中 .internal 豁免、补充 mariadb 驱动名、支持逗号分隔 CORS 列表中含 * 检测，并在 safe_urlparse 内提前访问 parsed.port 以捕获非法端口。
- **V3**：已全部应用 4 项评审建议并新增专项回归测试验证通过（mariadb+弱密码、db.internal 远程判定、多源 CORS 含 *、非法 Redis 端口安全降级）；--self-test 复验 12/12 通过。

## 权威参照

- [Shlink Official Documentation — Environment Variables](https://shlink.io/documentation/environment-variables/)
- [Shlink GitHub Repository — shlinkio/shlink](https://github.com/shlinkio/shlink)
- [OWASP Cheat Sheet Series — Docker & Secrets Management](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
