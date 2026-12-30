# CoreDNS Corefile DNS 安全配置审计器 CLI

- **项目 ID**：`coredns-corefile-sec-auditor--gem18e5--p07`
- **所属批次**：`20261230-gem-18e5`（槽位 `P07`）
- **类别**：`C` — DevSecOps 与工程安全审计
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`
- **真实需求证据**：Kubernetes 集群默认采用 CoreDNS，错误配置开放区域传送（transfer { to * }）、缺失 loop 插件、暴露 pprof/metrics 或未加密上游转发是云原生基础设施安全审计的常见高危项。

## 项目简介

零依赖离线 CoreDNS Corefile 安全审计 CLI（规则 DNS-001 至 DNS-006），支持花括号作用域栈解析，检测开放 AXFR 区域传送、明文上游转发、缺失环路保护、调试日志与管理端口暴露。

## 使用与验证

运行 `python3 coredns_sec_audit.py --self-test` 执行自测，或 `python3 coredns_sec_audit.py <Corefile> --json` 审计 Corefile。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 272 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-18e5。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #2（MAJOR）：V1 行级正则解析无法处理单行服务器块（如 . { forward . 8.8.8.8 }）与嵌套 transfer { to * } 子块，且未按花括号深度区分顶层插件与子指令。
- **V3**：重写为花括号栈作用域解析器，完整支持单行块、多行嵌套子块（含 transfer { to * }）以及 depth==1 顶层插件识别；--self-test 全通过（bad=6, good=0）。

## 权威参照（≥3）

- [CoreDNS Official Manual — Corefile Syntax & Plugins](https://coredns.io/manual/toc/#configuration)
- [CoreDNS transfer / forward / loop / pprof Plugin Docs](https://coredns.io/plugins/transfer/)
- [Kubernetes DNS Security & CoreDNS Hardening Best Practices](https://kubernetes.io/docs/tasks/administer-cluster/dns-custom-nameservers/)
