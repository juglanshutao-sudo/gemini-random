# BIND 9 named.conf DNS 安全静态审计器 (BIND 9 named.conf Security Auditor)

- **批次 / 槽位**: `20261230-g15u` / `P07`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/auditor.py`
- **独立评审**: 1 独立红队评审 (Security CLI Red-Team)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

面向权威与递归 BIND 9 服务器的 named.conf 静态安全审计 CLI，自动检测开放递归/缓存、无限制 AXFR 区域传送、动态 DNS 更新暴露、DNSSEC 关闭、rndc 控制面暴露与弱 TSIG 算法，输出 SARIF 2.1.0。

## 核心机制

采用单趟引号感知词法注释剥离器（支持 /* */、//、# 且不破坏字符串字面量），构建 acl 符号表递归展开命名 ACL 并用 ipaddress 识别 0.0.0.0/0 与 ::/0，同时免疫 !any 否定项误报。

## V2–V3 实测结果与验收结论

通过红队测试与 CLI/SARIF 验证：准确检出命名 ACL 间接指向 0.0.0.0/0、::/0 无限制 AXFR、controls inet 0.0.0.0 与 hmac-md5 弱 TSIG 密钥，且含 !any; 的加固配置零误报。

## V2 独立对抗评审整改摘要

- 修复 CRITICAL 绕过：新增 acl 符号表递归展开与 ipaddress 零前缀 CIDR 检测（捕获 0.0.0.0/0 与 ::/0），并跳过 !any 否定词元消除误报。
- 重写为单趟引号感知注释剥离器，将 recursion yes 审计收紧至 options/view 块级作用域，并新增 controls 通配符监听与 hmac-md5 弱 TSIG 规则。
- 补齐静态 RULE_CATALOG 与 CLI/SARIF 端到端测试。

## 真实需求证据

- https://github.com/advisories/GHSA-qhh7-j7w3-xfxq
- https://github.com/advisories/GHSA-84m6-p53c-x4wp
- https://github.com/advisories/GHSA-xmqp-6cj2-2hh3
- https://github.com/advisories/GHSA-gqgx-hgvf-f75f

## 参考项目与文献

- https://bind9.readthedocs.io/en/stable/reference.html
- https://bind9.readthedocs.io/en/stable/dnssec-guide.html
- https://bind9.readthedocs.io/en/stable/chapter5.html
- https://bind9.readthedocs.io/en/v9.18.13/reference.html
