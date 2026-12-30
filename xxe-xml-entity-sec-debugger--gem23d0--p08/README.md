# XXE 与 Billion Laughs XML 实体安全离线调试器 (`P08`)

- **批次**：`20261230-gem-23d0` · **类别**：`C` (交互式安全 Payload 调试器) · **入口**：`index.html`
- **独立评审数**：1 · **状态**：已完成 (`V3`)
- **需求证据**：针对真实运维/安全工程高频配置失误与已知 CVE/CWE 风险（已通过离线对抗用例验证）。

## 简介

离线静态分析 XML 中的外部通用/参数实体（CWE-611）、OOB 外带、XInclude、递归实体循环与 Billion Laughs 指数膨胀倍数（CWE-776），内置 Java/Python/libxml2 加固清单。

## 迭代与评审记录（V0–V3）

- **V2 独立评审**：独立评审 #1 发现 1 项 CRITICAL（innerHTML 渲染未转义 URI 导致 DOM XSS）与 4 项 MAJOR（XXE-006 循环检测死代码、参数实体膨胀漏报、UTF-16LE BOM 漏报、CDATA 误报）。
- **V3 修复与复验**：V3 添加 escapeHtml 彻底消除 DOM XSS，剥离 CDATA、规范化 UTF-16 BOM/NUL、拆分通用/参数实体表并修复循环 Infinity 传播，Node 5 项对抗用例全通过。

## 权威参照

- [OWASP XML External Entity (XXE) Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/XML_External_Entity_Prevention_Cheat_Sheet.html)
- [MITRE CWE-611: Improper Restriction of XML External Entity Reference](https://cwe.mitre.org/data/definitions/611.html)
- [MITRE CWE-776: Improper Restriction of Recursive Entity References in DTDs](https://cwe.mitre.org/data/definitions/776.html)
