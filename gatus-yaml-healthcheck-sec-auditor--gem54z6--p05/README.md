# Gatus 健康检查服务 config.yaml 安全审计器

- **项目编号**：`gatus-yaml-healthcheck-sec-auditor--gem54z6--p05`
- **所属批次**：`20261231-gem-54z6`（槽位 `P05`）
- **分类**：C · 真实需求驱动的工程安全审计与协议调试
- **当前阶段**：`V3`（已完成）
- **独立评审份数**：`1`
- **入口文件**：`audit_gatus.py`

## 项目简介

面向自托管 Gatus 状态页的离线 YAML 安全审计 CLI，检测明文 Basic 密码、未鉴权 /metrics、全网卡绑定（0.0.0.0/::）、云元数据 SSRF 探测端点、TLS 跳过校验与存储 DSN 明文凭据（self-test 7/0）。

## 验证与复测结果

- python3 audit_gatus.py --self-test -> GATUS SELF-TEST PASS: insecure=7, hardened=0。

## 迭代与评审修复记录

- **V0**：完成历史 848 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能/算法实现、自测与基准实验。
- **V2**：组织 1 名独立只读评审员进行源码、边界与统计审计。
- **V3**：采纳独立评审员 B 意见：强化 has_auth 对空字典凭据的校验、补充 IPv6 '::'/空地址全网卡检测、增加 endpoints 非列表类型保护、对 SSRF 主机名剥离尾部点号，并为 YAML/文件读取添加优雅异常退出（exit 2），重跑 --self-test 通过（7/0）。

## 权威参照

- [Gatus Official GitHub Repository — Configuration & Security](https://github.com/TwiN/gatus)
- [OWASP Server-Side Request Forgery (SSRF) Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
- [CIS Benchmark / OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
