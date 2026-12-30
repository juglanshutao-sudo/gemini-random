# Linux rsyslog.conf 远程日志转发与 TLS 加密安全审计器

- **项目 ID**：`rsyslog-conf-forwarding-sec-auditor--gem27b4--p05`
- **所属批次**：`20261230-gem-27b4`（槽位 `P05`）
- **类别**：`C` — 真实运维安全与配置合规审计工具
- **当前阶段**：`V3`（已完成，独立评审数：1）
- **入口文件**：`rsyslog_auditor.py`

## 简介

零依赖离线审计 /etc/rsyslog.conf 的 6 类高危日志安全缺陷（UDP 明文 @ 转发、无 TLS 的 TCP @@ 与单/多行 RainerScript omfwd、anon 匿名 TLS 认证、宽松 $FileCreateMode、未设限 imudp/imtcp 监听、$PrivDropToUser root），支持引号感知注释剥离与 JSON 输出。

## 真实需求证据

真实运维合规刚需：企业集中日志收集（SIEM）中误配明文 @/@@ 转发或 StreamDriverAuthMode=anon 会导致敏感审计日志在跨网段传输中被窃听或中间人篡改，违反 CIS/SOC2/ISO27001 要求。

## 复现与验证

```bash
python3 rsyslog_auditor.py --self-test
```

## V0–V3 迭代与独立评审记录

- **V0**：与历史 416 个项目完成零重叠查重并在 `lab/coordination` 登记。
- **V1**：完成核心实现、单元测试/唯一解校验/12 种子对比实验与图表视觉审查。
- **V2**：完成 1 名独立只读子智能体代码与方法学审计。
- **V3**：独立评审 #2 发现 2 个 MAJOR（注释中的 gtls/$AllowedSender 绕过检测、多行 RainerScript action(type="omfwd") 误报）及 1 个 MINOR（校验 StreamDriver 与 StreamDriverMode=1 同时生效）；V3 已全部修复并新增回归自测，--self-test 100% PASS。

## 权威参照（≥ 3 项）

- [rsyslog Documentation — Encrypting Syslog Traffic with TLS](https://www.rsyslog.com/doc/tutorials/tls_cert_summary.html)
- [rsyslog omfwd Output Module Manual](https://www.rsyslog.com/doc/configuration/modules/omfwd.html)
- [CIS Distribution Independent Linux Benchmark (Logging / rsyslog)](https://www.cisecurity.org/benchmark/distribution_independent_linux)
