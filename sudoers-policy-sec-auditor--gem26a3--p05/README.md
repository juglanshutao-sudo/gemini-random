# Linux sudoers 权限提升与 GTFOBins 安全策略审计器

- **项目 ID**：`sudoers-policy-sec-auditor--gem26a3--p05`
- **所属批次**：`20261230-gem-26a3`（槽位 `P05`）
- **类别**：`C` — 真实运维安全与配置合规审计工具
- **状态**：`已完成 (V3)`
- **独立评审人数**：`1`
- **主入口**：`sudoers_auditor.py`

## 简介

离线审计 /etc/sudoers 配置中的 8 类高危提权风险（!env_reset、LD_PRELOAD env_keep、!authenticate、NOPASSWD: ALL、通配符注入、GTFOBins 无 NOEXEC、不安全 #includedir 与相对路径），支持续行拼接、Cmnd_Alias 展开与逐段 NOEXEC 追踪。

## 真实需求证据

真实运维安全高频痛点：企业 Linux 主机配置 sudoers 时误放行 NOPASSWD: ALL、通配符或 vim/less/awk 等 GTFOBins 可直接导致本地提权（CVE/红队常见入口），CI/CD 急需零依赖静态审计。

## V2 独立评审与 V3 修复复验

独立评审 #2 发现 2 个 MAJOR（env_keep -= 误报与反斜杠续行漏报）及 2 个 MINOR（逐段 NOEXEC 与 Cmnd_Alias 展开）；V3 已全部修复并新增回归自测，--self-test 100% PASS。

## 权威参考资料

- [sudoers(5) Manual — Sudo Project](https://www.sudo.ws/docs/man/sudoers.man/)
- [GTFOBins — Curated list of Unix binaries for privilege escalation](https://gtfobins.github.io/)
- [CIS Linux Distribution Independent Benchmark](https://www.cisecurity.org/benchmark/distribution_independent_linux)
