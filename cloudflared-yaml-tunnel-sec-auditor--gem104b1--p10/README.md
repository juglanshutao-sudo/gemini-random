# Cloudflare Tunnel (cloudflared config.yaml) 入站安全审计器

- **项目 ID**：`cloudflared-yaml-tunnel-sec-auditor--gem104b1--p10`
- **批次 / 槽位**：`20270102-gem-104b1` / `P10`
- **分类**：C · 安全配置审计与协议调试
- **入口文件**：`audit_cloudflared.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：1

## 项目简介

基于 PyYAML 审计 cloudflared ingress 路由与隧道全局配置（CFD-001 至 CFD-010）；V3 增强末尾兜底规则对 path 字段及 403/404/503 状态码的识别、统一服务协议前缀大小写规范化，并补充核验 Zero Trust Access 的 teamName 与 audTag 非空。

## 真实需求证据

Cloudflare Tunnel（cloudflared）在生产环境暴露内网 Web/SSH/RDP 服务时，常见缺失末尾 catch-all 拒绝规则、noTLSVerify: true、非 HTTP 协议缺少 Zero Trust Access JWT 校验与跨主机明文 HTTP 源站等安全隐患。

## V0–V3 迭代与评审修复记录

- **V0**：完成全历史 1,648 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**：完成核心源码、自动化校验脚本与基准实验。
- **V2 独立评审**：独立评审 B（MINOR_FIX）：指出末尾兜底规则未排斥含 path 的规则且仅认 404、协议前缀匹配区分大小写、CFD-008 未验证 teamName 与 audTag 非空。
- **V3 修复与复验**：补齐 path 排斥与 403/404/503 兜底识别、统一 svc.strip().lower() 匹配并在 CFD-008 强制校验 teamName 与 audTag 非空，自测 10 项高危检出、安全基线 100/100。

## 权威参照（≥3）

- [Cloudflare Docs — Tunnel Configuration File & Ingress Rules](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/configure-tunnels/local-management/configuration-file/)
- [Cloudflare Docs — Origin Configuration & Access JWT Validation](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/configure-tunnels/origin-configuration/)
- [NIST SP 800-207 — Zero Trust Architecture](https://csrc.nist.gov/publications/detail/sp/800-207/final)
