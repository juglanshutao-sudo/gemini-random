# P05 — Prometheus Alertmanager (alertmanager.yml) Webhook 与密钥安全审计器

- **项目 ID**：`alertmanager-yml-webhook-sec-auditor--gem33b2--p05`
- **所属批次**：`20261231-gem-33b2`
- **类别**：`C`（安全配置审计与协议合规工程工具）
- **入口文件**：`alertmanager_auditor.py`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

递归静态审计 Prometheus alertmanager.yml 配置，检测 insecure_skip_verify: true、SMTP/Receiver TLS 禁用、非回环明文 HTTP webhook、硬编码凭据（含 authorization.credentials）及关闭 send_resolved 审计告警。

## 真实需求证据

云原生 SRE 与 GitOps 仓库中，alertmanager.yml 常因内联 slack_api_url/bearer_token/authorization.credentials 或测试遗留 insecure_skip_verify: true 引发密钥泄露与告警通道劫持风险。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`alertmanager_auditor.py`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #2 指出 _is_loopback 子串匹配可被 http://localhost.attacker.example 绕过，且 SECRET_KEYS 缺少 authorization.credentials 字段（MINOR）。
- **V3**：V3 改用 urllib.parse.urlparse().hostname 精确判定回环地址并补充 credentials 密钥审计规则，复验 --self-test 2/2 PASSED（含伪造 localhost 与 authorization.credentials 用例）。

## 权威参照

- [Prometheus Alertmanager Official Configuration Documentation](https://prometheus.io/docs/alerting/latest/configuration/)
- [Prometheus Security Model & TLS Configuration](https://prometheus.io/docs/operating/security/)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
