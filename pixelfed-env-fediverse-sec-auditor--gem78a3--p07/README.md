# Pixelfed 自托管图片联邦平台 .env 安全配置审计器

- **项目编号**：`pixelfed-env-fediverse-sec-auditor--gem78a3--p07`
- **所属批次**：`20270101-gem-78a3`（P07）
- **类别**：C · 自托管与DevSecOps配置安全审计
- **当前阶段**：V3（已完成）
- **独立评审人数**：1

## 项目简介

离线审计 Pixelfed `.env` 的 Python 安全配置审计器（PX-01~PX-07），支持 export 前缀与引号感知行内注释解析，覆盖 APP_DEBUG、32 字节高熵 base64 APP_KEY、HTTPS/production 环境、DB/Redis 强口令、安全 Cookie、开放注册邮箱验证与通配反代信任头检测。

## 真实需求证据

Pixelfed 基于 Laravel 构建，真实生产部署中若遗留 APP_DEBUG=true、使用低熵/未生成的 APP_KEY、未强制 SESSION_SECURE_COOKIE 或设置 TRUST_PROXIES=* / 0.0.0.0/0，极易导致 Ignition 凭据泄露与限流绕过。

## V3 评审修复与复验记录

响应独立评审意见：(1) `parse_env` 支持 `export ` 前缀与引号感知 `#` 行内注释剥离；(2) `APP_KEY` 增加最小字节熵检查（`len(set(raw_k)) >= 8`）并更新加固示例为高熵 32 字节密钥；(3) `TRUST_PROXIES` 扩展至 `* / ** / 0.0.0.0/0 / ::/0`。复验 PASS（insecure=7, score=0; hardened=0, score=100）。

## 权威参照

- [Pixelfed Official Installation & Environment Docs](https://docs.pixelfed.org/running-pixelfed/installation/)
- [Pixelfed GitHub Repository](https://github.com/pixelfed/pixelfed)
- [Laravel Deployment Security Best Practices](https://laravel.com/docs/deployment)
