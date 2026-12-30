# RabbitMQ 配置默认账户、TLS 与管理端口安全审计器 CLI

- **项目 ID**：`rabbitmq-conf-sec-auditor--gem19f3--p06`
- **所属批次**：`20261230-gem-19f3`（槽位 `P06`）
- **类别**：`C` — DevSecOps 与工程安全审计
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`
- **真实需求证据**：RabbitMQ 生产部署中远程开放默认 guest、暴露未加密 5672/15672 端口或禁用 TLS 对端校验是常见高危配置缺陷，离线静态校验可在发布前拦截风险。

## 项目简介

零依赖离线 RabbitMQ rabbitmq.conf 安全审计 CLI（规则 RMQ-001 至 RMQ-006），基于 ipaddress 校验远程 guest 登录、非回环明文 AMQP 端口、TLS 对端证书校验、弱协议版本、硬编码密码与管理 HTTP 暴露。

## 使用与验证

运行 `python3 rabbitmq_sec_audit.py --self-test` 执行自测，或 `python3 rabbitmq_sec_audit.py <rabbitmq.conf> --json` 审计配置。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 288 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-19f3。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #2（MAJOR）：V1 中 RMQ-002 漏报 [::]:5672 与局域网 IP 且误报 ::1:5672；RMQ-003 把 listeners.ssl.default=none 当作已启 TLS 且未检 fail_if_no_peer_cert=false；RMQ-004 漏报 tlsv1.0；RMQ-001 漏报 loopback_users=none；RMQ-006 在同时配 SSL 端口时漏报明文 management.tcp.port。
- **V3**：引入 ipaddress.ip_address.is_loopback 精确判定 IPv4/IPv6 监听暴露、严格过滤 listeners.ssl=none 并补齐 fail_if_no_peer_cert 检查、纳入 tlsv1.0/sslv2 与 loopback_users=none、无条件审计暴露的 management.tcp.port；--self-test PASS（bad=6, good=0）。

## 权威参照（≥3）

- [RabbitMQ Official Production Checklist & Access Control](https://www.rabbitmq.com/docs/access-control)
- [RabbitMQ Official TLS Support Documentation](https://www.rabbitmq.com/docs/ssl)
- [CIS / NIST Message Broker Hardening Guidance](https://www.rabbitmq.com/docs/production-checklist)
