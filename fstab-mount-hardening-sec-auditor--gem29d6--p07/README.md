# Linux /etc/fstab 分区挂载选项（nodev/nosuid/noexec）离线安全审计器

- **项目 ID**：`fstab-mount-hardening-sec-auditor--gem29d6--p07`
- **所属批次**：`20261230-gem-29d6`（槽位 `P07`）
- **类别**：`C` — 真实需求驱动的离线安全与配置审计工具
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`fstab_auditor.py`

## 简介

离线审计 /etc/fstab 分区挂载安全基线，严格按 mount(8) 从左到右后置生效语义评估 /tmp、/var/tmp、/dev/shm、/home、/var/log 的 nodev/nosuid/noexec，并检测 NFS/CIFS 明文密码（password=/pass=）与未加固网络挂载。

## 真实需求证据

真实需求证据：CIS Linux Benchmark 第 1.1 节核心要求为 /tmp 与 /dev/shm 等世界可写挂载点强制开启 nodev,nosuid,noexec，防止攻击者在临时目录上传并执行提权载荷或利用 fstab 明文 CIFS 凭据。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #2 MAJOR 已全量修复并复验：实现 mount(8) 从左到右 last-wins 选项求值（精准拦截 `noexec,exec` 与 `noexec,defaults` 绕过）、posixpath.normpath 规范化路径（拦截 `/tmp/`）并补充 CIFS `pass=` 与 `users/owner/group` 检测（--self-test 全通过）。

## 快速运行与复现

```bash
python3 fstab_auditor.py --self-test
```

## 权威参照（≥ 3 个）

- [fstab(5) — Linux Manual Page](https://man7.org/linux/man-pages/man5/fstab.5.html)
- [mount(8) — Linux Manual Page (Filesystem-independent mount options)](https://man7.org/linux/man-pages/man8/mount.8.html)
- [MITRE ATT&CK T1548.001 — Setuid and Setgid](https://attack.mitre.org/techniques/T1548/001/)
