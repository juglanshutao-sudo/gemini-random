# P10 — EMQX (emqx.conf) MQTT 代理认证与 TLS 安全配置审计器

- **项目 ID**：`emqx-conf-mqtt-sec-auditor--gem34c1--p10`
- **所属批次**：`20261231-gem-34c1`
- **类别**：`C`（安全配置审计与协议合规工程工具）
- **入口文件**：`emqx_auditor.py`
- **独立评审人数**：1
- **当前状态**：已完成（V3）

## 概述

块级解析 EMQX emqx.conf（HOCON / Key-Value），支持行内注释剥离，审计 allow_anonymous=true、authorization.no_match=allow、verify_none / fail_if_no_peer_cert=false、默认密码 public、TLSv1.0/1.1 及多行 listeners.tcp/ssl enable=false 状态。

## 真实需求证据

工业物联网与车联网 MQTT 代理（EMQX）常因保留 allow_anonymous=true、默认控制台密码 public 或未关闭明文 1883 端口导致设备遥测窃听与指令注入。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、真实参照调研与协调分支登记。
- **V1**：完成核心实现（`emqx_auditor.py`）与自动化测试/数值基准验证。
- **V2**：独立评审员 #2 发现 2 项 MAJOR 与 2 项 MINOR：多行 HOCON 块中 listeners.tcp.default { enable = false } 会误报 EMQX-006，禁用态 listeners.ssl.default { enable = false } 会漏报 EMQX-007；需剥离行内注释并检查 fail_if_no_peer_cert=false。
- **V3**：V3 实现括号栈追踪的 HOCON 监听器块解析、引号感知行内注释剥离与 fail_if_no_peer_cert 检测，复验 --self-test 2/2 PASSED。

## 权威参照

- [EMQX 5.x Official Documentation — Security & Authentication](https://docs.emqx.com/en/emqx/latest/access-control/authn/authn.html)
- [EMQX 5.x — Enable SSL/TLS for MQTT Listeners](https://docs.emqx.com/en/emqx/latest/network/emqx-mqtt-tls.html)
- [OASIS MQTT v5.0 Security Considerations](https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html)
