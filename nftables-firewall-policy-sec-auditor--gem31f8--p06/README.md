# Linux nftables (/etc/nftables.conf) 防火墙策略安全审计器

- **项目编号**：`nftables-firewall-policy-sec-auditor--gem31f8--p06`（Batch `20261230-gem-31f8` / `P06`）
- **类别**：`C` — 真实工程安全与协议合规审计器
- **状态**：`已完成 (V3)` | **入口**：`nftables_auditor.py`
- **独立评审**：1 名只读独立子智能体评审

## 简介
面向 Linux 生产防火墙 /etc/nftables.conf 的静态安全审计器，检测 input/forward 链显式或隐式默认 accept、无源限制管理端口暴露（含端口集合与端口区间 20-25）、缺失有状态回包与回环规则，抵御注释分号注入与 0.0.0.0/0 伪限制绕过。

## 真实验证记录
- `python3 nftables_auditor.py --self-test -> 4/4 PASSED (V3 hardened)`

## V0–V3 迭代日志
- V0: 调研生产 nftables 误配事故（隐式默认 accept、管理端口公网暴露），定义 NFT-001..006 规则。
- V1: 实现花括号作用域解析、反斜杠续行处理与 3 组基础自测。
- V2: 独立评审员 #2 发现 3 项 MAJOR 绕过：引号注释内分号注入覆盖 policy drop、端口区间 20-25 漏检、ip saddr 0.0.0.0/0 伪源限制绕过。
- V3: 实现引号感知分号拆分、strip_nft_rule_comment、端口区间展开及通配 CIDR 拒绝，新增对抗用例并通过 4/4 自测。

## 权威参照
- Netfilter nftables Official Wiki & nft(8) Manual Page
- CIS Linux Benchmark — Section 3.5.2 (Configure nftables)
- Red Hat Enterprise Linux 9 Securing Networks — Getting Started with nftables
