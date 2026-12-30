# Linux GRUB2 grub.cfg 启动引导安全加固审计器

- **项目 ID**：`grub-cfg-boot-hardening-sec-auditor--gem27b4--p10`
- **所属批次**：`20261230-gem-27b4`（槽位 `P10`）
- **类别**：`C` — 真实运维安全与配置合规审计工具
- **当前阶段**：`V3`（已完成，独立评审数：1）
- **入口文件**：`grub_auditor.py`

## 简介

离线审计 Linux /boot/grub/grub.cfg 与 /etc/default/grub 中的 6 类引导层安全漏洞（明文 password 指令、selinux=0/apparmor=0 禁用 MAC、nokaslr/pti=off/mitigations=off 关闭内核缓解、init=/bin/sh 后门覆盖、缺少 set superusers + password_pbkdf2 认证、过长启动超时），支持引号感知注释剥离。

## 真实需求证据

真实服务器物理/控制台安全基线：未加 PBKDF2 密码锁的 GRUB2 或误留 selinux=0 / nokaslr 内核参数会令拥有控制台访问权限的攻击者直接进入单用户 root shell 或绕过 KASLR/KPTI 防护。

## 复现与验证

```bash
python3 grub_auditor.py --self-test
```

## V0–V3 迭代与独立评审记录

- **V0**：与历史 416 个项目完成零重叠查重并在 `lab/coordination` 登记。
- **V1**：完成核心实现、单元测试/唯一解校验/12 种子对比实验与图表视觉审查。
- **V2**：完成 1 名独立只读子智能体代码与方法学审计。
- **V3**：独立评审 #2 指出 3 个 MINOR（引号感知行内注释剥离、支持带引号 timeout="30"、强制同时存在 set superusers 与 password_pbkdf2）；V3 已全部修复并新增回归自测，--self-test 100% PASS。

## 权威参照（≥ 3 项）

- [GNU GRUB Manual 2.12 — Authentication and authorisation](https://www.gnu.org/software/grub/manual/grub/html_node/Authentication-and-authorisation.html)
- [Linux Kernel Admin Guide — Kernel Parameters (nokaslr / pti / mitigations)](https://www.kernel.org/doc/html/latest/admin-guide/kernel-parameters.html)
- [CIS Distribution Independent Linux Benchmark Section 1.4 (Bootloader)](https://www.cisecurity.org/benchmark/distribution_independent_linux)
