# Uptime Kuma 自托管监控平台 .env 生产安全配置审计器

- **项目编号**：`uptime-kuma-env-monitoring-sec-auditor--gem45q6--p05`（Batch `20261231-gem-45q6` / `P05`）
- **分类**：C — 安全审计与协议诊断工程工具（含真实需求证据）
- **入口文件**：`audit_uptime_kuma.py`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

面向自托管 Uptime Kuma 实例的零依赖 Python .env/Docker 环境变量离线安全审计器，覆盖点击劫持头关闭、0.0.0.0/:: 暴露、明文 BASE_URL、弱数据库口令、NODE_TLS_REJECT_UNAUTHORIZED=0 与宽松 TRUST_PROXY。

## 真实需求证据

自托管 Uptime Kuma 运维部署中常见为规避自签名证书报错而全局开启 NODE_TLS_REJECT_UNAUTHORIZED=0，或误设 UPTIME_KUMA_TRUST_PROXY=1/true 与 0.0.0.0 暴露，导致全站 TLS 校验失效与 IP 限流绕过。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 704 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #2 发现升级状态机 .env 解析器（支持 export\t、引号+行内注释、转义引号与 Tab 注释）、支持 IPv4-mapped IPv6 回环与 unquote 密码解码、补充 TRUST_PROXY 数值跳数/宽 CIDR 检测并接入 DATABASE_URL 审计（--self-test PASS: vuln=7, hardened=0）。

## 权威参考（≥3）

- [Uptime Kuma Official Wiki: Environment Variables](https://github.com/louislam/uptime-kuma/wiki/Environment-Variables)
- [Uptime Kuma Reverse Proxy & Security Hardening](https://github.com/louislam/uptime-kuma/wiki/Reverse-Proxy)
- [OWASP Node.js Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Nodejs_Security_Cheat_Sheet.html)
