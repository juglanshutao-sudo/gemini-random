# Linux Crontab 计划任务提权与通配符注入离线安全审计器

- **项目 ID**：`crontab-job-privesc-sec-auditor--gem28c5--p05`
- **所属批次**：`20261230-gem-28c5`（槽位 `P05`）
- **类别**：`C` — 真实需求驱动的离线安全与配置审计工具
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`crontab_auditor.py`

## 简介

面向 Linux 运维与安全基线检查的离线 Crontab 审计 CLI，精准识别可写 PATH（/tmp、/var/tmp、/dev/shm、.）、tar/rsync/chown/chmod 通配符注入（GTFOBins）、curl|sh 管道执行、世界可写脚本与危险 0777 权限。

## 真实需求证据

真实需求证据：Linux 本地提权（MITRE ATT&CK T1053.003 Scheduled Task/Job: Cron）与 CIS Linux Benchmark 5.1 节持续将不安全 cron PATH 与 tar 通配符注入列为生产主机高频高危错误配置。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #2 MINOR 已全量修复并复验：支持引号感知行内注释剥离、tar/rsync/chown `--` 选项终止符防误报、/dev/shm/ 子目录 PATH 检测与 `chmod -R 0777` 递归匹配（--self-test 全通过）。

## 快速运行与复现

```bash
python3 crontab_auditor.py --self-test
```

## 权威参照（≥ 3 个）

- [MITRE ATT&CK T1053.003 — Scheduled Task/Job: Cron](https://attack.mitre.org/techniques/T1053/003/)
- [Unix Wildcards Gone Wild — Leon Juranic (Exploit-DB / DefenseCode)](https://www.exploit-db.com/papers/33930)
- [crontab(5) — Linux Manual Page](https://man7.org/linux/man-pages/man5/crontab.5.html)
