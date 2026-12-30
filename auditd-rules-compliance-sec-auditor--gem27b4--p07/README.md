# Linux auditd audit.rules CIS 合规静态审计器

- **项目 ID**：`auditd-rules-compliance-sec-auditor--gem27b4--p07`
- **所属批次**：`20261230-gem-27b4`（槽位 `P07`）
- **类别**：`C` — 真实运维安全与配置合规审计工具
- **当前阶段**：`V3`（已完成，独立评审数：1）
- **入口文件**：`auditd_auditor.py`

## 简介

离线检查 Linux /etc/audit/audit.rules 的 7 项 CIS 4.1 关键基线（禁止 -e 0 关闭审计、禁止 -f 0 静默丢弃、强制 -e 2 不可变锁定、/etc/passwd 与 /etc/shadow 精确路径监控、/etc/sudoers 提权范围监控、execve/execveat 命令执行审计、-b >= 8192 缓冲区）。

## 真实需求证据

真实安全合规与取证需求：等保 2.0 / PCI-DSS / CIS 均强制要求内核级审计策略具备不可变锁（-e 2）与核心身份/特权文件监控，运维部署前需要零依赖自动化门禁校验。

## 复现与验证

```bash
python3 auditd_auditor.py --self-test
```

## V0–V3 迭代与独立评审记录

- **V0**：与历史 416 个项目完成零重叠查重并在 `lab/coordination` 登记。
- **V1**：完成核心实现、单元测试/唯一解校验/12 种子对比实验与图表视觉审查。
- **V2**：完成 1 名独立只读子智能体代码与方法学审计。
- **V3**：独立评审 #2 指出 3 个 MINOR（缺失 -b 未告警、\b 误匹配 /etc/passwd-、补充 execveat）；V3 已全部修复并新增回归自测，--self-test 100% PASS。

## 权威参照（≥ 3 项）

- [audit.rules(7) — Linux Manual Page](https://man7.org/linux/man-pages/man7/audit.rules.7.html)
- [Neo23x0/auditd — Best Practice Auditd Configuration](https://github.com/Neo23x0/auditd)
- [CIS Distribution Independent Linux Benchmark Section 4.1 (auditd)](https://www.cisecurity.org/benchmark/distribution_independent_linux)
