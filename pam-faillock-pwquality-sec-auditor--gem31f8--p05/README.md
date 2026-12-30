# Linux PAM pwquality & faillock CIS 5.4 安全合规审计器

- **项目编号**：`pam-faillock-pwquality-sec-auditor--gem31f8--p05`（Batch `20261230-gem-31f8` / `P05`）
- **类别**：`C` — 真实工程安全与协议合规审计器
- **状态**：`已完成 (V3)` | **入口**：`pam_auditor.py`
- **独立评审**：1 名只读独立子智能体评审

## 简介
针对生产 Linux 主机 /etc/security/pwquality.conf 与 faillock.conf 的 CIS Benchmark 5.4 自动化审计工具，支持行内注释剥离、末次定义生效（last-wins）、字符类 credit 等价性、手动解锁 unlock_time=0 及非法值对抗检测。

## 真实验证记录
- `python3 pam_auditor.py --self-test -> 5/5 PASSED (V3 hardened)`

## V0–V3 迭代日志
- V0: 依据 CIS 5.4 梳理 pwquality 与 faillock 高危弱配置需求与审计规则集。
- V1: 实现 pam_auditor.py 命令行工具与 5 组内置自测，支持 JSON 输出与合规退出码。
- V2: 独立评审员 #2 发现 dictcheck/enforcing 非数字值未拦截、flag=0 误判启用、引号数字未去引号等 4 项 MINOR 问题。
- V3: 全面加固 _is_flag_enabled、_unquote、转义引号注释剥离及严格整数校验，5/5 自测全部通过。

## 权威参照
- CIS Distribution Independent Linux Benchmark v2.0.0 — Section 5.4 (PAM Password & Lockout)
- Linux-PAM pam_faillock(8) & faillock.conf(5) Manual Pages
- libpwquality pwquality.conf(5) Official Documentation
