# Grist 自托管协作表格 .env 安全审计器

- **项目编号**：`grist-env-spreadsheet-sec-auditor--gem62h5--p07`（批次 `20261231-gem-62h5` · 槽位 `P07`）
- **分类**：C · 真实需求安全配置审计与协议调试器
- **入口文件**：`audit_grist.py`
- **探索研发**：否 ｜ **真实需求证据**：是 ｜ **独立评审数**：1

## 项目摘要

面向开源电子表格数据库 Grist 的生产环境 .env 离线安全审计器，检查沙箱隔离（GRIST_SANDBOX_FLAVOR）、认证模式、会话密钥熵值、APP_HOME_URL HTTPS、TypeORM 数据库密码与 SSL（支持布尔及 JSON 对象 rejectUnauthorized 校验）以及 Redis 认证。内置自测实测 secure=0、vulnerable=11。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 976 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 PASS_WITH_MINOR：建议解析 JSON 格式 TYPEORM_SSL 并拦截 rejectUnauthorized=false，同时在 safe_urlparse 中提前访问 parsed.port 捕获非法端口。
- **V3**：新增 is_typeorm_ssl_secure JSON 解析校验并加固 safe_urlparse；回归测试确认 rejectUnauthorized:false 触发 GRIST-009、rejectUnauthorized:true 放行，--self-test 11/11 通过。

## 权威参照

- [Grist Official Documentation — Self-Managed Grist & Environment Variables](https://support.getgrist.com/self-managed/)
- [Grist Core GitHub Repository — gristlabs/grist-core](https://github.com/gristlabs/grist-core)
- [TypeORM Documentation — Connection Options & SSL Configuration](https://typeorm.io/data-source-options)
