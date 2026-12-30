# OpenSSH sshd_config 基线加固静态审计器

- **项目 ID**：`openssh-sshd-sec-auditor--gem17d2--p10`
- **批次**：`20261230-gem-17d2`（槽位 `P10`）
- **类别**：`C` — DevSecOps 与工程安全审计
- **入口文件**：`sshd_sec_audit.py`
- **独立评审数**：1 名
## 项目简介

遵循 OpenSSH first-match-wins 语义与 Match 条件块作用域的 sshd_config 离线审计 CLI（规则 SSH-001 至 SSH-006），支持令牌级弱算法解析（自动放行 '-algo' 禁用项）。

## 真实需求证据

OpenSSH 服务器常因 PermitRootLogin yes、弱 CBC/SHA1 加密套件、重复指令覆盖误判或 Match 块配置疏漏暴露于暴力破解与降级攻击（Mozilla OpenSSH Guidelines & CIS Linux Benchmark 核心检查项）。

## V0–V3 迭代与独立评审闭环

- **V0**：零重叠查重（对照历史 256 项目）与 `lab/coordination` 登记。
- **V1**：完成核心功能实现、单元测试 / 数值校验与首轮实验运行。
- **V2（独立评审）**：独立评审 #2（MAJOR）：V1 记录了 seen 却未跳过后续重复全局指令，违背 first-match-wins；未隔离 Match 块；WEAK_CRYPTO 子串匹配误报 '-aes128-cbc' 移除项；docstring 声称检查 UsePAM 但未实现。
- **V3（修复复验）**：严格执行全局 first-match-wins；独立追踪 Match 块作用域；按逗号拆分加密套件令牌并忽略 '-' 前缀禁用项；补齐 UsePAM no 检测并全部纳入自测断言。

## 真实权威参照

- [OpenBSD sshd_config(5) Official Manual Page](https://man.openbsd.org/sshd_config)
- [Mozilla Infosec OpenSSH Server Guidelines](https://infosec.mozilla.org/guidelines/openssh)
- [CIS Distribution Independent Linux Benchmark (SSH Server)](https://www.cisecurity.org/benchmark/distribution_independent_linux)
