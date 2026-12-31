# Wallabag 自托管稍后阅读服务 .env 安全配置审计器

- **项目 ID**：`wallabag-env-readlater-sec-auditor--gem56b8--p06`
- **批次号**：`20261231-gem-56b8`（槽位 `P06`）
- **分类**：C · 自托管配置与协议安全离线审计工具
- **入口文件**：`audit_wallabag.py`
- **状态**：已完成（V3，独立评审 1 份）

## 项目摘要

离线静态审计 Wallabag .env 的 7 类安全项（弱 Symfony 密钥、明文 HTTP 域名、开放注册、注册开启时未校验邮箱、非 SQLite 弱数据库口令、关闭 2FA、调试模式），内置自测不安全样本 7 项命中、加固样本 0 误报。

## 真实需求证据

Wallabag 官方 Docker 镜像与部署手册提示默认占位密钥 ThisTokenIsNotSoSecretChangeIt、开放公开注册、关闭双因素认证及误启 Symfony dev/APP_DEBUG 模式是常见生产安全隐患。

## V0–V3 迭代记录

- **V0**：完成历史 880 项目零重叠查重与 `lab/coordination` 登记。
- **V1**：完成核心实现与首轮单元/数值/实验验证。
- **V2**：完成 1 名独立只读评审员代码与结果审查。
- **V3**：采纳独立评审员 B 意见：将 WLB-NO-EMAIL-CONFIRM 严格限定在开放注册时触发、兼容 PHP/Symfony 布尔值 1/0、将 APP_ENV=production 识别为生产环境并统一 export 正则解析，自测通过（7/0）。

## 权威参照（≥ 3 项）

- [Wallabag Documentation — Parameters & Environment Configuration](https://doc.wallabag.org/en/admin/parameters.html)
- [Wallabag Docker Official Repository — Environment Variables](https://github.com/wallabag/docker)
- [Symfony Security Best Practices](https://symfony.com/doc/current/security.html)
