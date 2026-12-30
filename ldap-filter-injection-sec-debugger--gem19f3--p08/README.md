# RFC 4515 LDAP 查询过滤器离线语法树解析与注入风险调试器

- **项目 ID**：`ldap-filter-injection-sec-debugger--gem19f3--p08`
- **所属批次**：`20261230-gem-19f3`（槽位 `P08`）
- **类别**：`C` — DevSecOps 与工程安全审计
- **状态 / 阶段**：`已完成` / `V3`
- **独立评审人数**：`1`
- **真实需求证据**：企业目录服务（Active Directory / OpenLDAP）鉴权与搜索过滤器极易因未转义用户输入触发 CWE-90 LDAP 注入，离线 AST 调试器可避免将生产目录查询泄露给第三方在线工具。

## 项目简介

纯浏览器本地零上传 RFC 4515 LDAP 过滤器递归下降 AST 解析器与安全调试工具，检测 NUL 截断、嵌套析取永真鉴权绕过、敏感凭据属性盲注枚举、非法转义序列并提供安全转义工具。

## 使用与验证

在浏览器中打开 `index.html`，输入 LDAP 过滤器查看 RFC 4515 语法树与安全审计结果。

## V0–V3 迭代与独立评审记录

- **V0**：完成历史 288 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-19f3。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #1（MAJOR）：V1 第 87 行字符串字面量 (\00) 缺少双反斜杠导致渲染出真实 NUL 字节；LDAP-002 仅检直接子节点漏报嵌套 (|(uid=admin)(&(objectClass=*)))；敏感属性通配同时触发 LDAP-003 与 LDAP-006 产生重复告警。
- **V3**：修正第 87 行转义为 (\\00)、升级 LDAP-002 递归检测嵌套析取永真通配、去重敏感属性 LDAP-003/006 分支，并通过 Node.js vm.Script 语法核验。

## 权威参照（≥3）

- [RFC 4515 — Lightweight Directory Access Protocol (LDAP): String Representation of Search Filters](https://datatracker.ietf.org/doc/html/rfc4515)
- [OWASP LDAP Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/LDAP_Injection_Prevention_Cheat_Sheet.html)
- [MITRE CWE-90 — Improper Neutralization of Special Elements used in an LDAP Query](https://cwe.mitre.org/data/definitions/90.html)
