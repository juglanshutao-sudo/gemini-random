# P07 — PrivateBin 零知识加密粘贴板 `conf.php` (INI) 安全审计器

- **项目 ID**: `privatebin-ini-paste-sec-auditor--gem87j2--p07`
- **批次**: `20270101-gem-87j2` | **分类**: `C` (真实运维需求与离线安全审计工具) | **状态**: `已完成 (V3)`
- **入口文件**: `audit_privatebin.py` | **独立评审**: `1 名`

## 概述

面向开源零知识加密粘贴板 PrivateBin 的离线 `conf.php` (INI) 安全审计 CLI，检测 basepath 明文 HTTP、超大 sizelimit 滥用、无速率限制、过宽 CSP（不区分大小写识别 unsafe-inline/unsafe-eval）、未禁用的危险附件与弱默认过期策略。

## 真实需求证据

PrivateBin 官方配置文档（conf.sample.php）与安全加固指南反复强调必须收紧 `cspheader`、`sizelimit`、HTTPS `basepath` 与 `[traffic] limit` 防刷；生产部署中因 INI 行内注释或误放宽 CSP 导致 XSS/存储耗尽的风险常见。

## 验证与 V3 迭代记录

- **实测验证**: python3 audit_privatebin.py --self-test -> PRIVATEBIN SELF-TEST PASS: insecure=7, hardened=0（含行内注释回归用例）。
- **V3 修复与复验**: 根据独立评审（V2 Fail 阻断项）彻底修复：在 _get() 中实现引号感知的 ;/# 行内注释剥离，修复行内注释绕过 basepath 与 sizelimit 规则的问题；将 CSP unsafe-inline/unsafe-eval 检测改为不区分大小写；补充行内注释回归用例并通过自测（insecure=7, hardened=0）。

## 参考来源

- [PrivateBin Official Wiki — Configuration Guide (conf.php)](https://github.com/PrivateBin/PrivateBin/wiki/Configuration)
- [PrivateBin Security Hardening Recommendations](https://github.com/PrivateBin/PrivateBin/wiki/Security)
- [OWASP Content Security Policy Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html)
