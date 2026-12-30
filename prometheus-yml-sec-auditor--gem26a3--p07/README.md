# Prometheus prometheus.yml 凭据泄露与 TLS 安全审计器

- **项目 ID**：`prometheus-yml-sec-auditor--gem26a3--p07`
- **所属批次**：`20261230-gem-26a3`（槽位 `P07`）
- **类别**：`C` — 真实运维安全与配置合规审计工具
- **状态**：`已完成 (V3)`
- **独立评审人数**：`1`
- **主入口**：`prometheus_auditor.py`

## 简介

离线审计 prometheus.yml 中的 7 类安全与可靠性隐患（insecure_skip_verify、内联 bearer_token/password/authorization.credentials、明文 HTTP 传凭据、http:// remote_write/read、过大 scrape_timeout 支持 ms/s/m/h）。

## 真实需求证据

真实可观测性安全需求：Prometheus 配置文件常在 GitOps 仓库中误提交内联 bearer_token/authorization.credentials 或关闭 TLS 校验，导致监控凭据泄露。

## V2 独立评审与 V3 修复复验

独立评审 #2 发现 1 个 CRITICAL（https:// remote_write 配 password_file 误报 PROM-004）、1 个 MAJOR（遗漏 authorization.credentials）及 2 个 MINOR；V3 已修复块级 scheme 追踪与新规则 PROM-007，--self-test PASS。

## 权威参考资料

- [Prometheus Configuration Documentation](https://prometheus.io/docs/prometheus/latest/configuration/configuration/)
- [Prometheus Security Model](https://prometheus.io/docs/operating/security/)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
