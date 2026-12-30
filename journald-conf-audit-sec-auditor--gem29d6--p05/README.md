# Linux systemd-journald.conf 日志持久化与防篡改离线安全审计器

- **项目 ID**：`journald-conf-audit-sec-auditor--gem29d6--p05`
- **所属批次**：`20261230-gem-29d6`（槽位 `P05`）
- **类别**：`C` — 真实需求驱动的离线安全与配置审计工具
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`journald_auditor.py`

## 简介

离线审计 Linux /etc/systemd/journald.conf 的 CIS 日志安全基线，检测 Storage=volatile/none 重启丢日志、缺失 Forward Secure Sealing（Seal=yes）、关闭压缩与 Syslog 转发、限流禁用及缺失磁盘配额。

## 真实需求证据

真实需求证据：CIS Distribution Independent Linux Benchmark 第 4.2.2 节明确要求配置 journald 持久化存储、日志压缩与远程转发，并启用前向安全封缄（FSS）防止入侵后篡改审计证据。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #2 MINOR 已全量修复并复验：严格遵循 systemd.syntax(7) 禁止错误剥离行内注释、支持全量布尔同义词（on/off/y/n/t/f）、覆盖 RateLimitBurst=00、RateLimitIntervalSec=0s 与空/零 SystemMaxUse（--self-test 全通过）。

## 快速运行与复现

```bash
python3 journald_auditor.py --self-test
```

## 权威参照（≥ 3 个）

- [journald.conf(5) — systemd Manual Page](https://www.freedesktop.org/software/systemd/man/latest/journald.conf.html)
- [systemd.syntax(7) — systemd Configuration Syntax](https://www.freedesktop.org/software/systemd/man/latest/systemd.syntax.html)
- [CIS Benchmarks — Linux Logging & Auditing Controls](https://www.cisecurity.org/cis-benchmarks)
