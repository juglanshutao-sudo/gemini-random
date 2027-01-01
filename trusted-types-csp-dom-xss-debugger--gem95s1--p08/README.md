# W3C Trusted Types & CSP DOM-XSS 离线策略审计与 Sink 仿真调试器

- **项目 ID**：`trusted-types-csp-dom-xss-debugger--gem95s1--p08`
- **批次号**：`20270101-gem-95s1`（槽位 `P08`）
- **类别**：`C` — 安全配置审计与协议离线安全调试器
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）

## 项目简介

纯离线交互式浏览器安全调试器，解析 Content-Security-Policy 头部并执行 TT-001 至 TT-006 共 6 项 Trusted Types / CSP 审计规则与 DOM Sink（innerHTML / script.src / eval / document.write）阻断仿真。V3 彻底修复输出面板自 XSS 转义漏洞（escHtml）、补全 trusted-types 'none' 语义并修正单 default 策略告警。

## 真实需求证据

前端安全工程师在落地 W3C Trusted Types 防御 DOM-XSS 时，容易因遗漏 require-trusted-types-for 'script'、误配通配符 * 或宽松 default 回退策略导致防护失效，亟需离线即时验证工具。

## 独立评审与 V3 复验记录

响应独立评审 Reviewer-B（PASS with security suggestion）：V3 新增 escHtml() 对仿真输出与告警字段全面 HTML 转义以消除自 XSS，显式支持 trusted-types 'none'，并修正 TT-004 在单独出现 default 策略时触发告警，经 Node VM 回归验证通过。

## 权威参照（≥ 3 项）

- [W3C Trusted Types Editor's Draft Specification](https://w3c.github.io/trusted-types/dist/spec/)
- [MDN Web Docs: Trusted Types API & CSP require-trusted-types-for](https://developer.mozilla.org/en-US/docs/Web/API/Trusted_Types_API)
- [web.dev: Prevent DOM-based Cross-Site Scripting Vulnerabilities with Trusted Types](https://web.dev/articles/trusted-types)
