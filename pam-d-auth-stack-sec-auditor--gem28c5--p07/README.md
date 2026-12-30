# Linux /etc/pam.d 认证栈配置漏洞与空密码绕过离线审计器

- **项目 ID**：`pam-d-auth-stack-sec-auditor--gem28c5--p07`
- **所属批次**：`20261230-gem-28c5`（槽位 `P07`）
- **类别**：`C` — 真实需求驱动的离线安全与配置审计工具
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`pam_auditor.py`

## 简介

离线静态审计 Linux /etc/pam.d/* 认证配置文件，精准发现 pam_permit.so 无条件放行、nullok/nullok_secure 空密码登录、sufficient 顺序旁路、弱哈希（md5/sha256）、缺失密码复杂度与 pam_faillock.so preauth 暴力破解锁定。

## 真实需求证据

真实需求证据：CIS Linux Benchmark 第 5.3 节（Configure PAM）与 NIST SP 800-53 IA-5 明确要求定期审计 PAM 认证栈，错误放置 pam_permit.so 或保留 nullok 可直接导致无密码 root/SSH 绕过。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #2 MAJOR 已全量修复并复验：新增方括号复杂控制语法 `[success=1 default=ignore]` 解析、`nullok_secure` 覆盖、`@include`/`substack` 继承感知防误报及 `pam_faillock.so preauth` 校验（--self-test 全通过）。

## 快速运行与复现

```bash
python3 pam_auditor.py --self-test
```

## 权威参照（≥ 3 个）

- [pam.conf(5) — Linux-PAM Manual Page](https://man7.org/linux/man-pages/man5/pam.conf.5.html)
- [pam_faillock(8) — Linux-PAM Manual Page](https://man7.org/linux/man-pages/man8/pam_faillock.8.html)
- [Red Hat Enterprise Linux — Configuring Authentication and Authorization in RHEL (PAM)](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9/html/configuring_authentication_and_authorization_in_rhel/)
