# Samba smb.conf 文件共享离线安全基线审计工具

- **项目 ID**：`samba-smb-conf-sec-auditor--gem22c9--p07`
- **所属批次**：`20261230-gem-22c9`（槽位 `P07`）
- **分类**：C — 安全审计与配置治理
- **定位与评审**：含真实需求证据（1 名独立评审）
- **入口文件**：`samba_sec_audit.py`

## 项目简介

离线审计 Samba smb.conf 的文件共享安全基线 CLI，支持引号安全行内注释剥离与分节作用域解析，检测 SMBv1（NT1）启用、未强制 server signing/smb encrypt、map to guest、匿名可写共享（含 guest ok/public/guest only）与 wide links 符号链接逃逸。

## 真实需求证据

内网 NAS 与企业文件服务器中 Samba 开启 SMBv1、关闭签名加密或暴露可写匿名共享是勒索软件横向移动与 Symlink 逃逸的高发入口，离线审计 smb.conf 具有直接工程落地价值。

## 运行与验证

运行 `python3 samba_sec_audit.py --self-test` 或 `python3 samba_sec_audit.py /etc/samba/smb.conf`。

## V0–V3 迭代记录

- **V0**：完成历史 336 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-22c9。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #2 发现 2 个 MAJOR 缺陷：未剥离参数行尾 #/; 注释导致合规配置误报 SMB-002/003/004；以及漏检 guest only = yes / only guest = yes 匿名共享配置。
- **V3**：新增引号安全行内注释剥离并补齐 guest only / only guest 匿名共享规则，--self-test 全量 PASS（bad=6, good=0, inline_comments_and_guest_only=PASS）。

## 权威参照

- [Samba Official Docs — smb.conf(5) Manual Page](https://www.samba.org/samba/docs/current/man-html/smb.conf.5.html)
- [Samba Wiki — Server Security & SMB3 Encryption Hardening](https://wiki.samba.org/index.php/SMB3_kernel_status)
- [CISA — Securing SMB Protocols & Disabling SMBv1](https://www.cisa.gov/news-events/alerts/2017/01/16/smb-security-best-practices)
