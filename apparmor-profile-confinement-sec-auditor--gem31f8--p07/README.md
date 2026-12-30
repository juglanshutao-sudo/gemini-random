# Linux AppArmor MAC 配置文件隔离边界安全审计器

- **项目编号**：`apparmor-profile-confinement-sec-auditor--gem31f8--p07`（Batch `20261230-gem-31f8` / `P07`）
- **类别**：`C` — 真实工程安全与协议合规审计器
- **状态**：`已完成 (V3)` | **入口**：`apparmor_auditor.py`
- **独立评审**：1 名只读独立子智能体评审

## 简介
针对 /etc/apparmor.d/* 强制访问控制策略的静态安全审计器，检测 complain 宽松模式、多能力高危 Linux Capabilities、全局/etc 写权限、shadow 通配符读取、无隔离执行转换（ux/Ux/pux）与原始套接字访问，准确区分 deny 拒绝规则与嵌套子配置栈。

## 真实验证记录
- `python3 apparmor_auditor.py --self-test -> 3/3 PASSED (V3 hardened)`

## V0–V3 迭代日志
- V0: 梳理容器与宿主机 AppArmor 逃逸风险（complain 模式、sys_admin、ux 执行转换）并定义 AA-001..006。
- V1: 实现行内注释剥离、deny 规则豁免、精确路径/权限词法分离与基础自测。
- V2: 独立评审员 #2 发现 2 项 MAJOR 缺陷（多能力单行规则漏检、带 attachment 路径的 profile 头未识别）及 2 项 MINOR（嵌套子配置退出栈、shadow 通配符）。
- V3: 修复多 capability 词法拆分、profile attachment 正则、profile_stack 出栈追踪与 /etc/shadow* 检测，3/3 自测通过。

## 权威参照
- AppArmor Core Policy Reference (apparmor.d(5) Manual Page)
- Ubuntu Server Security Guide — AppArmor Confinement
- CIS Ubuntu Linux Benchmark — Section 1.6.1 (Configure AppArmor)
