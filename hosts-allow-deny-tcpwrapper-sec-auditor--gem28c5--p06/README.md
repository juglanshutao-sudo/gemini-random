# Linux /etc/hosts.allow 与 hosts.deny TCP Wrappers 离线安全审计器

- **项目 ID**：`hosts-allow-deny-tcpwrapper-sec-auditor--gem28c5--p06`
- **所属批次**：`20261230-gem-28c5`（槽位 `P06`）
- **类别**：`C` — 真实需求驱动的离线安全与配置审计工具
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`tcpwrapper_auditor.py`

## 简介

离线审计 Linux TCP Wrappers 访问控制策略（hosts.allow / hosts.deny），检测缺失默认拒绝、全通放行（ALL: ALL / 0.0.0.0/0 / [::]/0）、spawn/twist 命令注入（含 %h/%c 占位符）及反斜杠续行隐藏规则。

## 真实需求证据

真实需求证据：CIS Distribution Independent Linux Benchmark 与传统政企/工业控制 Linux 主机仍广泛依赖 TCP Wrappers 作为主机层纵深防御，spawn/twist 元字符注入与 IPv6 全通漏检为常见审计痛点。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #2 MAJOR 已全量修复并复验：修复 `ALL: ALL EXCEPT` 检测、大小写无关 `ALL`、IPv6 方括号安全冒号切分与 `[::]/0` 匹配、反斜杠续行折叠、完整 `%[hHcunadp]` 注入检测及引号感知 `#` 注释（--self-test 全通过）。

## 快速运行与复现

```bash
python3 tcpwrapper_auditor.py --self-test
```

## 权威参照（≥ 3 个）

- [hosts_access(5) — Linux Manual Page](https://man7.org/linux/man-pages/man5/hosts_access.5.html)
- [hosts_options(5) — Linux Manual Page](https://man7.org/linux/man-pages/man5/hosts_options.5.html)
- [TCP Wrapper — Wikipedia](https://en.wikipedia.org/wiki/TCP_Wrapper)
