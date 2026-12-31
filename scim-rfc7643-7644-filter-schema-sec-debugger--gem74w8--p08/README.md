# P08 · SCIM 2.0 (RFC 7643/7644) 过滤表达式与资源 Schema 离线安全审计器

- **项目 ID**：`scim-rfc7643-7644-filter-schema-sec-debugger--gem74w8--p08`
- **所属批次**：`20270101-gem-74w8`（`gem74w8`）
- **分类**：C · 自托管配置与协议离线安全审计工具
- **状态**：已完成（V3）
- **独立评审人数**：1 名
- **入口文件**：`index.html`
## 项目简介

纯离线 SCIM 2.0（RFC 7643/7644）过滤表达式与 JSON 资源安全审计工作台，支持括号/嵌套深度 DoS 检测、valuePath（attr[subfilter]）子过滤校验、完整 attr op value 三元组验证、SQL/NoSQL 注入载荷拦截（对合法引号内撇号如 "O'Brien" 零误报），以及 writeOnly password 泄露、大小写不敏感 HTTP meta.location/groups/members $ref 告警与核心 User userName 必填校验。

## 真实需求证据

企业 SSO/IdP（Okta、Entra ID、Keycloak）对接 SCIM 2.0 用户同步接口时，常出现过滤器解析器 DoS、SQL/NoSQL 注入、响应中意外回传 writeOnly password 字段或明文 HTTP $ref 链接等高危安全缺陷。

## V0–V3 迭代与独立评审记录

1. **V0**：完成历史 1,168 项目零重叠查重与 `lab/coordination` 协调登记。
2. **V1**：完成核心实现与首轮单元测试/数值验证/12 种子基准实验。
3. **V2（独立评审）**：独立评审员 B 评 NEEDS_FIX：发现注入正则中 \$ne 后存在字面 ASCII 退格符 \x08 导致 $ne 漏检；撇号正则误报合法姓名 "O'Brien"；未支持 RFC 7644 §3.4.2.2 valuePath 且未拦截悬空运算符；资源审计漏检空字符串 password、大写 HTTP:// 及 members.$ref。
4. **V3（修复与复验）**：全面重写 auditScimFilter 与 auditScimResource：修复 \$ne\b 正则并区分引号内外注入判定、完整支持 attr[subfilter] 递归检验与三元组完整性检查、拦截任意 password 键（含空串）、大小写无关校验 meta.location/groups/members $ref 及核心 User 必填 userName；Node VM 5 项回归测试全部通过。

## 运行方式

在浏览器打开 `index.html`，粘贴 SCIM 过滤表达式与 JSON 资源体，实时查看 RFC 7643/7644 合规与安全告警。

## 权威参考资料

- [IETF RFC 7643 — System for Cross-domain Identity Management: Core Schema](https://datatracker.ietf.org/doc/html/rfc7643)
- [IETF RFC 7644 — System for Cross-domain Identity Management: Protocol](https://datatracker.ietf.org/doc/html/rfc7644)
- [OWASP API Security Top 10](https://owasp.org/API-Security/)
