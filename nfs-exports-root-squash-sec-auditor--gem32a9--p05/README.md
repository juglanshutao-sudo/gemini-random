# Linux NFS /etc/exports 权限提升与 root_squash 安全配置审计器

- **项目编号**：`nfs-exports-root-squash-sec-auditor--gem32a9--p05`
- **所属批次**：`20261230-gem-32a9`（槽位 `P05`）
- **类别**：`C` — 安全配置审计与协议合规工程工具
- **入口文件**：`nfs_auditor.py`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

静态解析 Linux /etc/exports 配置文件，按 last-wins 选项优先级审计 no_root_squash 提权、全网通配符读写暴露、insecure 非特权端口与 Kerberos 认证缺失，支持 JSON/CLI 报告与 CI 门禁退出码。

## 真实需求证据

CIS Linux Benchmark 2.2.7 与生产 K8s/HPC 共享存储事故中，/etc/exports 误配 no_root_squash、通配符 *(rw) 或 insecure 端口是内网横向提权的高频根因。

## V0–V3 迭代与评审记录

- **V0**：完成零重叠立项核查、真实参照调研与 `lab/coordination` 登记。
- **V1**：完成核心源码实现与真实测试/基准验证。
- **V2 独立评审**：独立评审员 #2 指出互斥选项集合未按 last-wins 覆盖（如 no_root_squash 后接 root_squash）及 *.internal.corp 被误判为全网通配符的 MINOR 问题。
- **V3 修复复验**：V3 实现 NFS 选项顺序 last-wins 解析并收敛 _is_world_client 至真正全网通配目标，复验 --self-test 3/3 PASSED。

## 权威参照

- [Linux exports(5) Manual Page](https://man7.org/linux/man-pages/man5/exports.5.html)
- [CIS Distribution Independent Linux Benchmark](https://www.cisecurity.org/benchmark/distribution_independent_linux)
- [Red Hat Enterprise Linux — Securing NFS](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9/html/managing_file_systems/exporting-nfs-shares_managing-file-systems)
