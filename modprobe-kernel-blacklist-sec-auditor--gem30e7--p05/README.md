# Linux modprobe.d 内核模块黑名单与 CIS 禁用基线安全审计器

- **项目编号**: `modprobe-kernel-blacklist-sec-auditor--gem30e7--p05`
- **所属批次**: `20261230-gem-30e7` (`P05`)
- **类别**: `C` — 真实工程安全与策略合规离线审计工具
- **入口文件**: `modprobe_auditor.py`
- **探索研发项目**: `否 (1 名独立评审)`
- **真实需求证据**: `是`

## 简介

面向真实 Linux 服务器加固与 CIS Benchmark 1.1.1 / 3.4 审计需求，静态检测 /etc/modprobe.d/*.conf 中仅 blacklist 缺少 install /bin/false 导致的依赖绕过、非桩 install/remove 任意命令执行、不安全内核参数与最后生效覆盖风险。

## 迭代与独立评审复验（V0–V3）

- **V0**: 零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**: 实现核心程序与验证脚本/基准测试并完成首轮运行验证。
- **V2**: 组织 1 名独立只读子智能体执行代码、安全性与方法学审计。
- **V3**: 独立评审员 #2 发现 MINOR（行内注释未剥离导致误报与 remove 指令未审计）：V3 已实现空白前缀 # 注释剥离与 remove 非桩命令审计，5/5 自测场景全部通过。

## 权威参考资料

- [modprobe.d(5) — Linux Manual Page](https://man7.org/linux/man-pages/man5/modprobe.d.5.html)
- [CIS Distribution Independent Linux Benchmark (1.1.1 & 3.4)](https://www.cisecurity.org/benchmark/distribution_independent_linux)
- [Red Hat Enterprise Linux: Preventing Kernel Modules from Loading](https://access.redhat.com/solutions/41278)
