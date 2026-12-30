# Linux /etc/login.defs 密码生命周期与 UMASK 离线安全审计器

- **项目 ID**：`login-defs-password-policy-auditor--gem29d6--p10`
- **所属批次**：`20261230-gem-29d6`（槽位 `P10`）
- **类别**：`C` — 真实需求驱动的离线安全与配置审计工具
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`login_defs_auditor.py`

## 简介

离线审计 Linux /etc/login.defs 的影子口令策略与默认权限掩码，校验 PASS_MAX_DAYS、PASS_MIN_DAYS、PASS_WARN_AGE、ENCRYPT_METHOD（YESCRYPT/SHA512）、八进制 UMASK 位掩码（≥027）及 LOGIN_RETRIES。

## 真实需求证据

真实需求证据：CIS Linux Benchmark 第 5.4 节与等级保护 2.0 身份鉴别条款均将 /etc/login.defs 中的口令有效期、哈希算法与默认 UMASK 列为核心基线必查项。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #2 MINOR 已全量修复并复验：使用 ASCII 安全整数解析防止 Unicode 数字（如 `²`）引发崩溃、支持 2 位八进制 `UMASK 27`、遵循 login.defs(5) 注释语法并优化 `<=0` 告警文案（--self-test 全通过）。

## 快速运行与复现

```bash
python3 login_defs_auditor.py --self-test
```

## 权威参照（≥ 3 个）

- [login.defs(5) — Linux Manual Page](https://man7.org/linux/man-pages/man5/login.defs.5.html)
- [NIST SP 800-63B — Digital Identity Guidelines: Authentication](https://pages.nist.gov/800-63-3/sp800-63b.html)
- [shadow-utils — login.defs configuration reference](https://github.com/shadow-maint/shadow/blob/master/etc/login.defs)
