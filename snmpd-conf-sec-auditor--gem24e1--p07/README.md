# snmpd.conf Net-SNMP 协议与凭据安全审计 CLI

- **项目 ID**：`snmpd-conf-sec-auditor--gem24e1--p07`
- **批次**：`20261230-gem-24e1`（槽位 `P07`）
- **类别**：C · 离线安全配置审计 CLI
- **入口文件**：`snmpd_auditor.py`
- **当前状态**：已完成（V3） · 独立评审数：1

## 项目概述

针对 Net-SNMP snmpd.conf 的离线安全审计 CLI（支持 --json / --self-test），识别默认 public/private 团体字、开放源地址、读写 rwcommunity、SNMPv3 弱哈希 MD5/SHA1 与 DES 加密、noauth/authNoPriv 降级及 extend/exec 命令执行面。

## 真实需求证据

企业内网与监控主机常遗留默认 public 团体字、SNMPv3 MD5/DES 或无权限隔离的 extend 脚本，成为横向移动与信息泄露高频入口。

## V0—V3 迭代摘要

- **V0**：完成与历史 368 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成实现与自动化自测/实验验证。
- **V2**：接受 1 名独立只读评审审计。
- **V3**：修复 -s/-V/-Cn/-e 选项参数偏移导致的绕过漏报，补齐 com2sec6 与 IPv6 监听地址 udp6:[::]:161 / tcp:161 检测。

## 权威参考资料

- [Net-SNMP Official snmpd.conf(5) Manual](https://www.net-snmp.org/docs/man/snmpd.conf.html)
- [RFC 3414 — User-based Security Model (USM) for SNMPv3](https://datatracker.ietf.org/doc/html/rfc3414)
- [CIS Linux Benchmark — SNMP Server Hardening](https://www.cisecurity.org/cis-benchmarks)
