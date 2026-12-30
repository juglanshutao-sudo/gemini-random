# XPath 1.0 表达式注入检测与参数化安全调试器

- **项目编号**：`xpath-expr-injection-sec-debugger--gem20a7--p08`（Batch `20261230-gem-20a7` / `P08`）
- **类别**：`C` — 安全审计与配置治理
- **入口文件**：`index.html`
- **当前状态**：`已完成`（`V3`）

## 简介

纯前端 XPath 1.0 词法分析与注入安全调试器，支持实时分词高亮、永真恒等式/盲注函数/字符串拼接检测，并提供参数化 $var 绑定安全示范，零外部依赖。

## 真实需求证据

遗留企业 XML/SOAP/SAML 网关仍广泛存在拼接式 XPath 1.0 查询注入风险（OWASP CWE-643），提供纯本地词法解析、永真注入识别与参数化改写对照调试器有助于开发与安全评审人员快速排雷。

## 迭代记录（V0–V3）

- **V0**：完成历史 304 项目程序化零重叠查重并在 `lab/coordination` 登记立项。
- **V1**：完成核心功能实现、单元测试 / 数值验证脚本与首轮基准图表生成。
- **V2**：独立评审 #1 发现 1 个 MAJOR DOM XSS 隐患：异常处理分支直接将 e.message 拼入 fEl.innerHTML；同时确认词法器、正常告警 textContent 渲染及 Node 语法校验通过。
- **V3**：彻底移除 fEl.innerHTML 拼接，改用 document.createElement('div') + textContent 安全渲染语法报错，并经 Node 语法校验复验通过。

## 参考资料

- [OWASP — XPath Injection](https://owasp.org/www-community/attacks/XPATH_Injection)
- [MITRE CWE-643 — Improper Neutralization of Data within XPath Expressions](https://cwe.mitre.org/data/definitions/643.html)
- [W3C — XML Path Language (XPath) Version 1.0](https://www.w3.org/TR/xpath-10/)
