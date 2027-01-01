# Dawarich `.env` 自托管 GPS 轨迹服务安全审计器

- **项目编号**：`P06` / `dawarich-env-location-sec-auditor--gem85h0--p06`
- **所属批次**：`20270101-gem-85h0`（独立工作分支 `batch/20270101-gem-85h0`）
- **类别**：`C`（真实需求安全/工程工具）
- **入口文件**：`dawarich_env_auditor.py`
- **独立评审数**：1

## 简介

面向自托管 GPS 位置历史平台 Dawarich 的 `.env` 离线安全审计工具，覆盖 8 条规则（DW001–DW008）：SECRET_KEY_BASE 长度与熵值、RAILS_ENV、APPLICATION_PROTOCOL/HOSTS 主机分词与端口剥离、数据库弱口令、Redis 鉴权与弱密码、开放注册/DEMO_MODE 与 Prometheus 绑定地址。

## 迭代与复验记录（V0–V3）

- **V0**：完成立项登记、历史零重叠查重与最小原型骨架。
- **V1**：实现完整功能并执行自动化自测 / 12 种子可复现实验。
- **V2**：完成 1 名独立评审审查并定位边界缺陷。
- **V3**：采纳 Reviewer-B 意见：对 APPLICATION_HOSTS 逐项剥离端口/方括号（消除 localhost:3000 误报与 10.0.0.0 误触发 0.0.0.0）、增加 DW001 字符多样性检查、补充 REDIS_URL 弱口令检查、DW008 纳入 [::]/:: 并动态设置 DW007 键名；复测 PASS。

## 权威参照

- [Dawarich Official Documentation — Environment Variables](https://dawarich.app/docs/)
- [Dawarich GitHub Repository](https://github.com/Freika/dawarich)
- [Ruby on Rails Security Guide — Host Authorization & Secrets](https://guides.rubyonrails.org/security.html)
