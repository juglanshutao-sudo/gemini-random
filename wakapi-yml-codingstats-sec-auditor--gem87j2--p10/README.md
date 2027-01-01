# P10 — Wakapi 编程统计自托管服务 `config.yml` 安全审计器

- **项目 ID**: `wakapi-yml-codingstats-sec-auditor--gem87j2--p10`
- **批次**: `20270101-gem-87j2` | **分类**: `C` (真实运维需求与离线安全审计工具) | **状态**: `已完成 (V3)`
- **入口文件**: `audit_wakapi.py` | **独立评审**: `1 名`

## 概述

面向自托管开源 WakaTime 兼容后端 Wakapi 的离线 `config.yml` 安全审计 CLI，检测弱/全数字/低熵 `password_salt`、开放公网注册、非安全 Cookie（insecure_cookies）、公开排行榜暴露、公网无 TLS 监听与缺失邮件/限流保护。

## 真实需求证据

Wakapi 官方配置模板 `config.default.yml` 默认开启 `insecure_cookies: false` 以外的开发环境友好选项且 `password_salt` 为空字符串；自托管用户常误将 `insecure_cookies: true` 或纯数字/短口令盐值带入公网生产环境。

## 验证与 V3 迭代记录

- **实测验证**: python3 audit_wakapi.py --self-test -> WAKAPI SELF-TEST PASS: insecure=7, hardened=0。
- **V3 修复与复验**: 根据独立评审修复：新增 _is_true() 统一处理 YAML 字符串布尔值（'true'/'yes'/'1'/'on'），并增强 password_salt 强度校验以拒绝全数字或不同字符数少于 6 的弱盐值，复验通过（insecure=7, hardened=0）。

## 参考来源

- [Wakapi Official GitHub Repository — Configuration Reference (config.default.yml)](https://github.com/muety/wakapi/blob/master/config.default.yml)
- [Wakapi Documentation — Security & Production Deployment](https://github.com/muety/wakapi#configuration-options)
- [OWASP Password Storage & Session Management Cheat Sheets](https://cheatsheetseries.owasp.org/)
