# SigNoz 自托管可观测性平台 (.env / docker-compose) 离线安全审计器

- **批次 / 槽位**：`20261231-gem-72u6` / `P10`
- **分类**：C · 自托管配置与协议离线安全审计工具
- **状态**：已完成（`V3`）
- **独立评审数**：1 名
- **入口文件**：`audit_signoz.py`

## 项目简介

面向自托管 SigNoz + ClickHouse + OpenTelemetry 栈的离线安全审计器，检测弱 JWT 密钥、ClickHouse 弱口令与远程 TLS、OTLP 明文采集、匿名访问、严格 urlparse 外部 HTTP 端点以及 docker-compose 中 ClickHouse (9000/8123) 与 OTLP (4317/4318) 端口公网暴露。

## 真实需求证据

自托管可观测性栈集中存储全链路 Trace、日志与内部凭证，ClickHouse 9000/8123 或 OTLP 4317/4318 端口在 docker-compose 中误绑公网与空密码是最常见的遥测数据泄露根因。

## 实测验证结果

python3 audit_signoz.py --self-test 通过：vuln_findings=8, hardened_score=100。

## 独立评审与 V3 修复记录

- **V2 独立评审**：独立评审员 B 评 PASS_WITH_FIXES：指出 SNZ-006 子串匹配会被 http://localhost.evil.com 绕过、is_local 未剥离 :port 导致 localhost:9000 误报、SNZ-007 未剔除 YAML 注释行且漏检裸映射 - 9000:9000、[::]:4317:4317 及重映射宿主机端口。
- **V3 修复与复验**：改用 urlparse().hostname 严格判定 SNZ-006、在 is_local 中提取纯主机名、剔除 YAML 注释后覆盖 0.0.0.0/[::]/裸映射/重映射端口并放行 127.0.0.1 绑定，自测全通过。

## 参考资料

- [SigNoz Docs — Self-Host with Docker & Security](https://signoz.io/docs/install/docker/)
- [ClickHouse Docs — Security Hardening & Network Access](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings)
- [OpenTelemetry Collector Security Best Practices](https://opentelemetry.io/docs/security/config-best-practices/)
