# Fluent Bit fluent-bit.conf TLS 校验与明文凭据安全审计器

- **项目编号**：`fluentbit-conf-tls-http-sec-auditor--gem32a9--p07`
- **所属批次**：`20261230-gem-32a9`（槽位 `P07`）
- **类别**：`C` — 安全配置审计与协议合规工程工具
- **入口文件**：`fluentbit_auditor.py`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

静态审计 Fluent Bit classic 配置中的 [SERVICE] HTTP_Server 公网暴露、[OUTPUT]/[INPUT] 禁用 TLS 或 tls.verify Off、高危 tls.debug 日志泄漏以及明文硬编码密码/Token。

## 真实需求证据

云原生日志采集链路中 Fluent Bit 常处理含敏感字段的业务日志，误关 tls.verify、明文硬编码 HTTP_Passwd/Splunk_Token 或公网暴露 HTTP_Server 是高频审计项。

## V0–V3 迭代与评审记录

- **V0**：完成零重叠立项核查、真实参照调研与 `lab/coordination` 登记。
- **V1**：完成核心源码实现与真实测试/基准验证。
- **V2 独立评审**：独立评审员 #2 指出本机回环 Host 触发 FB-002 误报、缺少 opentelemetry/s3 插件与 bearer_token 等密钥名、以及 [INPUT] 段 tls.verify Off 漏检。
- **V3 修复复验**：V3 豁免 loopback Host 的 FB-002 误报，扩展远程输出插件与敏感键集合，并补齐 [INPUT] 段 tls.verify Off 审计（--self-test 2/2 PASSED）。

## 权威参照

- [Fluent Bit Official Documentation — TLS/SSL](https://docs.fluentbit.io/manual/administration/transport-security)
- [Fluent Bit Configuration File Format](https://docs.fluentbit.io/manual/administration/configuring-fluent-bit/classic-mode/configuration-file)
- [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)
