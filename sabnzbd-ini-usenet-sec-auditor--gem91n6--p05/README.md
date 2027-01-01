# SABnzbd `sabnzbd.ini` Usenet 下载器离线安全配置审计器

- **项目编号**：`sabnzbd-ini-usenet-sec-auditor--gem91n6--p05`（批次 `20270101-gem-91n6` · 槽位 `P05`）
- **分类**：`C` — 零依赖安全审计与运维工具（真实需求证据）
- **迭代状态**：`V3` 已完成（独立评审数：`1`）

## 简介与核心结果

针对自托管 Usenet 下载器 SABnzbd 的零依赖离线配置安全审计 CLI，内置 10 项核心检查规则（非回环绑定、HTTPS 开关、弱口令、API Key 强度、host_whitelist、权限掩码、外部脚本等），含高危/加固双样本自测。

## 快速运行

- 入口文件：`auditor.py`
- 运行方式：`python3 auditor.py`

## V0–V3 迭代与独立评审修复

- **V0**：完成历史批次去重登记与权威参照调研。
- **V1**：完成核心功能实现、单元测试/验证器/12 种子基准实验。
- **V2**：由 1 名独立只读子智能体执行代码与实验审查。
- **V3**：根据独立评审增强 parse_sab_ini 对引号外行内 #/; 注释的剥离，并对 misc.host 增加方括号剥离与小写归一化（正确识别 [::1]）。

## 权威参照（References）

- [SABnzbd Official Wiki — Configuration & Host Whitelist Security](https://sabnzbd.org/wiki/extra/hostname-check)
- [SABnzbd Official Wiki — HTTPS & Certificate Setup](https://sabnzbd.org/wiki/advanced/https)
- [NVD / CVE — SABnzbd Remote Code Execution & Auth Misconfiguration Advisories](https://nvd.nist.gov/vuln/search/results?query=sabnzbd)
