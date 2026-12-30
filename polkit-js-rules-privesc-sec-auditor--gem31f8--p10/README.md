# Linux Polkit JS 规则 (/etc/polkit-1/rules.d) 权限提升安全审计器

- **项目编号**：`polkit-js-rules-privesc-sec-auditor--gem31f8--p10`（Batch `20261230-gem-31f8` / `P10`）
- **类别**：`C` — 真实工程安全与协议合规审计器
- **状态**：`已完成 (V3)` | **入口**：`polkit_auditor.py`
- **独立评审**：1 名只读独立子智能体评审

## 简介
面向 Linux 系统权限管理的 Polkit JavaScript 规则静态安全审计器，识别无条件 polkit.Result.YES、缺失或过宽 action.id 前缀（org./org.freedesktop.）、仅凭本地会话授权、高危 polkit.spawn 命令执行及过宽 addAdminRule，支持正则字面量词法隔离与箭头函数解析。

## 真实验证记录
- `python3 polkit_auditor.py --self-test -> 4/4 PASSED (V3 hardened)`

## V0–V3 迭代日志
- V0: 梳理 Polkit JS 规则提权模式（无条件 YES、polkit.spawn、过宽前缀）并定义 PK-001..005。
- V1: 实现字符串感知注释剥离与 addRule/addAdminRule 括号扫描及 3 组自测。
- V2: 独立评审员 #2 发现 3 项 MAJOR 绕过（正则字面量含引号破坏词法、无花括号箭头函数漏检、变量中转 YES 绕过）及否定组检查问题。
- V3: 加入 JS 正则字面量词法状态、括号级回调提取、间接 YES 检测、否定 !subject.isInGroup 过滤与 org. 前缀拦截，4/4 自测通过。

## 权威参照
- freedesktop.org Polkit Reference Manual — polkit(8) Authorization Rules
- Red Hat Enterprise Linux Security Hardening — Managing Polkit Rules
- MITRE ATT&CK T1548 / Linux Privilege Escalation via Misconfigured Polkit Rules
