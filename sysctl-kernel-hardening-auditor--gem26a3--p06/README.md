# Linux sysctl.conf 内核网络与内存加固审计器

- **项目 ID**：`sysctl-kernel-hardening-auditor--gem26a3--p06`
- **所属批次**：`20261230-gem-26a3`（槽位 `P06`）
- **类别**：`C` — 真实运维安全与配置合规审计工具
- **状态**：`已完成 (V3)`
- **独立评审人数**：`1`
- **主入口**：`sysctl_auditor.py`

## 简介

离线审计 /etc/sysctl.conf 与 sysctl.d 基线（ASLR、kptr_restrict、IPv4/IPv6 all/default ICMP 重定向与源路由、IP 转发、SYN cookies、Yama ptrace、非特权 eBPF、符号链接保护、重复冲突与非整数告警）。

## 真实需求证据

真实系统加固需求：生产 Linux 节点与容器宿主机常遗漏 IPv4/IPv6 default 接口重定向关闭或误关闭 ASLR/SYN cookies，需轻量离线审计器接入配置巡检。

## V2 独立评审与 V3 修复复验

独立评审 #2 发现 1 个 MAJOR（遗漏 .default. 与 IPv6 键）及 1 个 MINOR（非整数静默跳过与重复键冲突）；V3 已补全 IPv4/IPv6 all+default 规则并新增 SYSCTL-010/011 告警，--self-test PASS。

## 权威参考资料

- [Linux Kernel Sysctl Documentation](https://www.kernel.org/doc/html/latest/admin-guide/sysctl/)
- [CIS Benchmark — Kernel Parameter Hardening](https://www.cisecurity.org/cis-benchmarks)
- [Lynis — Linux Security Auditing Tool](https://cisofy.com/lynis/)
