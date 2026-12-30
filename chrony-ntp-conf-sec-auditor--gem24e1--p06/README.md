# chrony.conf NTP/NTS 时间同步安全审计 CLI

- **项目 ID**：`chrony-ntp-conf-sec-auditor--gem24e1--p06`
- **批次**：`20261230-gem-24e1`（槽位 `P06`）
- **类别**：C · 离线安全配置审计 CLI
- **入口文件**：`chrony_auditor.py`
- **当前状态**：已完成（V3） · 独立评审数：1

## 项目概述

针对 Linux 时间同步守护进程 chrony.conf 的离线安全审计工具（支持 --json / --self-test），逐源审计 NTS/key 认证覆盖、开放 allow/cmdallow 放大风险、UDP cmdport 暴露、minsources、无限 makestep 与 root 权限运行。

## 真实需求证据

未加固的 NTP/Chrony 节点频繁暴露于公网导致 UDP 放大攻击或未认证时钟投毒（破坏 TLS 证书校验与分布式日志时序），需要离线 CI 门禁审计 chrony.conf。

## V0—V3 迭代摘要

- **V0**：完成与历史 368 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成实现与自动化自测/实验验证。
- **V2**：接受 1 名独立只读评审审计。
- **V3**：修复单源认证抑制全量 CHR-008 漏报问题（改为逐源审计）；补齐大小写不敏感的 ALL/0/0 ACL 检查、cmdport 后值覆盖语义，并放行 localhost cmdallow。

## 权威参考资料

- [Chrony Official Documentation — chrony.conf(5)](https://chrony-project.org/doc/4.5/chrony.conf.html)
- [RFC 8915 — Network Time Security (NTS) for NTP](https://datatracker.ietf.org/doc/html/rfc8915)
- [CISA Alert — NTP Amplification Attacks](https://www.cisa.gov/news-events/alerts/2014/01/13/ntp-amplification-attacks-using-cve-2013-5211)
