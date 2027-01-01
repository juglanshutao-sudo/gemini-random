# CryptPad (config.js / JSON) 端到端加密与沙箱域安全配置审计器

- **项目 ID**：`cryptpad-config-e2ee-sec-auditor--gem95s1--p05`
- **批次号**：`20270101-gem-95s1`（槽位 `P05`）
- **类别**：`C` — 安全配置审计与协议离线安全调试器
- **入口文件**：`audit_cryptpad.py`
- **当前阶段**：`V3`（已完成）

## 项目简介

纯离线 Python CLI 审计工具，解析 CryptPad config.js 与 JSON 配置（支持剥离 // 与 /* */ 注释、跨行数组及 500 * 1024 * 1024 算术表达式安全求值），执行 CP-001 至 CP-008 共 8 项安全规则（跨源沙箱域全元组比对、HTTPS、回环绑定、更新检测、注册限制、管理员公钥、上传上限与调试日志），V3 自测漏洞配置检出 9 项/0 分，加固配置 0 项/100 分。

## 真实需求证据

自托管 CryptPad 协作套件要求 httpSafeOrigin 与 httpUnsafeOrigin 严格隔离在不同源以防 iframe XSS 窃取端到端加密密钥；运维人员在配置 config.js 时频繁出现同源配置、0.0.0.0 直接暴露、空 adminKeys 或超大上传上限等高危失误。

## 独立评审与 V3 复验记录

响应独立评审 Reviewer-A（NEEDS_FIX）：V3 新增 JS 注释剥离器、跨行数组正则解析、AST 安全整数算术求值（支持 500 * 1024 * 1024）、CP-001 全 (scheme, host, port) 源比较，并在 self_test 中补齐 CP-004 与注释隔离回归测试并全部通过。

## 权威参照（≥ 3 项）

- [CryptPad Administrator Guide: config.js & Sandbox Domain Isolation](https://docs.cryptpad.org/en/admin_guide/installation.html)
- [CryptPad GitHub Repository: config.example.js](https://github.com/cryptpad/cryptpad/blob/main/config/config.example.js)
- [OWASP HTML5 Security Cheat Sheet: Sandboxed Iframes](https://cheatsheetseries.owasp.org/cheatsheets/HTML5_Security_Cheat_Sheet.html)
