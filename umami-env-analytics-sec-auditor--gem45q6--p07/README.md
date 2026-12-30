# Umami 开源网站统计平台 .env 生产安全配置审计器

- **项目编号**：`umami-env-analytics-sec-auditor--gem45q6--p07`（Batch `20261231-gem-45q6` / `P07`）
- **分类**：C — 安全审计与协议诊断工程工具（含真实需求证据）
- **入口文件**：`audit_umami.py`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

面向自托管 Umami 实例的 .env 离线安全审计 CLI，检测弱 APP_SECRET、弱 DATABASE_URL 口令、通配 ALLOWED_FRAME_URLS、明文站点/追踪脚本 URL、明文或弱口令 REDIS_URL、DISABLE_LOGIN 与生产 DEBUG。

## 真实需求证据

Umami 在 Docker/Vercel 自托管场景下高频出现 APP_SECRET 使用模板默认值、ALLOWED_FRAME_URLS 配置通配符或误开 DISABLE_LOGIN 导致统计后台裸奔与点击劫持（参见 Umami 官方环境变量文档）。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 704 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #2 发现升级状态机 .env 解析器、将 ALLOWED_FRAME_URLS 改为正则空白/逗号分词防绕过、补齐 TRACKER_SCRIPT_URL 明文 HTTP 检测与远程明文 redis:// 检测，并修复 DEBUG=FALSE 大小写误报（--self-test PASS: vuln=7, hardened=0）。

## 权威参考（≥3）

- [Umami Official Docs: Environment Variables](https://umami.is/docs/environment-variables)
- [Umami Official Docs: Running on Docker](https://umami.is/docs/running-on-docker)
- [OWASP Clickjacking Defense Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Clickjacking_Defense_Cheat_Sheet.html)
