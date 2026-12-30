# Linux logrotate.conf 权限提升（Logrotten）安全审计器

- **项目 ID**：`logrotate-conf-privesc-sec-auditor--gem27b4--p06`
- **所属批次**：`20261230-gem-27b4`（槽位 `P06`）
- **类别**：`C` — 真实运维安全与配置合规审计工具
- **当前阶段**：`V3`（已完成，独立评审数：1）
- **入口文件**：`logrotate_auditor.py`

## 简介

离线静态审计 /etc/logrotate.conf 与 /etc/logrotate.d/* 中的 5 类提权与信息泄露风险（/tmp 或 /home 通配符轮转、非 root 日志目录缺少 su <user> <group> 或使用 su root 导致的 Logrotten CVE-2019-3462 符号链接竞态、全局可读/可写 create 权限、copytruncate 截断竞态、postrotate 危险 shell 命令）。

## 真实需求证据

真实红队高频提权入口：Linux 服务器大量服务日志由非 root 用户（www-data/mysql/app）拥有，若 logrotate 未配置对应非 root 的 su 指令，低权限用户可通过 Logrotten 符号链接竞态向 /etc/cron.d 写入恶意任务直接提权至 root。

## 复现与验证

```bash
python3 logrotate_auditor.py --self-test
```

## V0–V3 迭代与独立评审记录

- **V0**：与历史 416 个项目完成零重叠查重并在 `lab/coordination` 登记。
- **V1**：完成核心实现、单元测试/唯一解校验/12 种子对比实验与图表视觉审查。
- **V2**：完成 1 名独立只读子智能体代码与方法学审计。
- **V3**：独立评审 #2 发现 2 个 MAJOR（su root 位于 create 之前漏报、全局 su root root 误判满足降权）及 3 个 MINOR（右花括号行尾注释、chmod 0777、冗余位掩码）；V3 已全部重构为块结束统一判定有效 su 用户并新增回归测试，--self-test 100% PASS。

## 权威参照（≥ 3 项）

- [Logrotten — Exploiting Logrotate (CVE-2019-3462 / tech.feedyourhead.at)](https://tech.feedyourhead.at/content/details-of-a-logrotate-race-condition)
- [logrotate(8) Linux Manual Page](https://man7.org/linux/man-pages/man8/logrotate.8.html)
- [NIST NVD — CVE-2019-3462](https://nvd.nist.gov/vuln/detail/CVE-2019-3462)
