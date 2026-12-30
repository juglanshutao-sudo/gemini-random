# Linux limits.conf 与 coredump.conf 核心转储及资源耗尽离线安全审计器

- **项目 ID**：`coredump-limits-conf-sec-auditor--gem29d6--p06`
- **所属批次**：`20261230-gem-29d6`（槽位 `P06`）
- **类别**：`C` — 真实需求驱动的离线安全与配置审计工具
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`coredump_limits_auditor.py`

## 简介

离线审计 /etc/security/limits.conf 与 /etc/systemd/coredump.conf，识别允许内存凭据泄露的核心转储（含 -1/unlimited 及后置非零覆盖）、缺失全局 * nproc 限制（Fork-Bomb DoS）与 unlimited memlock。

## 真实需求证据

真实需求证据：CIS Linux Benchmark 1.5.4 节要求禁用核心转储以防止进程崩溃将内存密钥/口令写入磁盘，同时生产多租户主机依赖 limits.conf 防御普通用户 Fork-Bomb 拒绝服务攻击。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #2 MAJOR 已全量修复并复验：新增 `-1` 无限制等价识别、全局 `* hard core` 后置覆盖（last-wins）检测、严格区分全局 `*` 与单用户 nproc 上限、隔离 `[Coredump]` 空段默认风险检测（--self-test 全通过）。

## 快速运行与复现

```bash
python3 coredump_limits_auditor.py --self-test
```

## 权威参照（≥ 3 个）

- [limits.conf(5) — Linux Manual Page](https://man7.org/linux/man-pages/man5/limits.conf.5.html)
- [coredump.conf(5) — systemd Manual Page](https://www.freedesktop.org/software/systemd/man/latest/coredump.conf.html)
- [MITRE CWE-528 — Exposure of Core Dump File to an Unauthorized Control Sphere](https://cwe.mitre.org/data/definitions/528.html)
