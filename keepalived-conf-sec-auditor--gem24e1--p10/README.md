# keepalived.conf VRRP 与脚本权限安全审计 CLI

- **项目 ID**：`keepalived-conf-sec-auditor--gem24e1--p10`
- **批次**：`20261230-gem-24e1`（槽位 `P10`）
- **类别**：C · 离线安全配置审计 CLI
- **入口文件**：`keepalived_auditor.py`
- **当前状态**：已完成（V3） · 独立评审数：1

## 项目概述

针对高可用组件 keepalived.conf 的离线安全审计工具（支持 --json / --self-test），检测缺失 enable_script_security、root 权限运行脚本、/tmp|/var/tmp|/dev/shm 临时路径脚本、VRRP 明文 auth_type PASS 与弱/短 auth_pass 及广播多播暴露。

## 真实需求证据

Keepalived 广泛用于 LVS/HAProxy/Kubernetes API VIP 高可用，缺失 enable_script_security 或将健康检查脚本置于可写目录是经典的本地提权（LPE）漏洞场景。

## V0—V3 迭代摘要

- **V0**：完成与历史 368 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成实现与自动化自测/实验验证。
- **V2**：接受 1 名独立只读评审审计。
- **V3**：补齐 vrrp_script 块内 script 路径的 /tmp|/var/tmp|/dev/shm 检测、引号剥离后的弱口令与长度检查，并修复 vrrp_has_auth 作用域越界问题。

## 权威参考资料

- [Keepalived Official Man Page — keepalived.conf(5)](https://www.keepalived.org/manpage.html)
- [RFC 5798 — Virtual Router Redundancy Protocol (VRRP) Version 3](https://datatracker.ietf.org/doc/html/rfc5798)
- [Red Hat Security Guide — Hardening Keepalived VRRP Scripts](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/)
