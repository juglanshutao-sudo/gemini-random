# Zero-Dependency Content-Security-Policy (CSP3) Header Policy Auditor

- **项目编号**：`csp-header-policy-lint--gem15b4--p07`（批次 `20261230-gem-15b4` / 槽位 `P07`）
- **分类**：C · 工程审计与开发工具
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`csp_policy_lint.py`

## 简介
Zero-dependency Python CLI auditing W3C CSP3 HTTP headers against 8 XSS/clickjacking rules (CSP-001..CSP-008) covering script-src, script-src-elem, script-src-attr, minimum 8-char nonce validation, wildcard subdomains, wasm-unsafe-eval, base-uri/frame-ancestors wildcards, and Report-Only detection.

## 真实需求证据
Web security and frontend teams routinely misconfigure Content-Security-Policy headers (e.g., wildcard subdomains, short nonces, script-src-elem bypasses, or shipping Report-Only in production) leading to XSS regressions; a CLI policy linter integrates directly into CI/CD.

## V0–V3 迭代摘要
- **V0**：零重叠查重（对比 224 个历史项目）并在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型并通过初始单元测试/语法检查。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：Inspected script-src-elem and script-src-attr alongside script-src, enforced >= 8-char nonce regex to suppress CSP-001, added wildcard subdomain (*.domain, https://*), javascript:/filesystem:, and 'wasm-unsafe-eval' detection, flagged base-uri */frame-ancestors *, and added CSP-008 for Content-Security-Policy-Report-Only headers.

## 权威参考
- [W3C Candidate Recommendation — Content Security Policy Level 3](https://www.w3.org/TR/CSP3/)
- [OWASP Content Security Policy Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html)
- [Google CSP Evaluator — Strict CSP Guidelines](https://csp-evaluator.withgoogle.com/)
