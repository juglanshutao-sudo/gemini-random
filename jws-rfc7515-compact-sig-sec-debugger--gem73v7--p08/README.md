# JWS (RFC 7515) Compact Serialization 离线签名安全调试器

- **项目 ID**：`jws-rfc7515-compact-sig-sec-debugger--gem73v7--p08`
- **批次 / 槽位**：`20261231-gem-73v7` / `P08`
- **分类**：C · 自托管配置与协议离线安全审计工具
- **入口文件**：`index.html`
- **独立评审人数**：1 名

## 项目简介与实测结果

100% 离线运行的 JWS (RFC 7515) Compact Serialization 安全审计与解码调试器，严格校验规范 Base64URL（拒绝 mod 4 == 1 与非零填充比特）、alg:none、HS/RS 混淆风险、jku/x5u/jwk/x5c、kid 绝对路径与穿越注入及完整 RFC 7515 §4.1.11 crit 校验。

## 真实需求证据

JWS/JWT 在 API 鉴权体系中长期高发 alg:none 绕过、RS256/HS256 算法混淆（CVE-2015-9235）、jku/x5u SSRF、kid 路径穿越与 crit 扩展未校等严重漏洞，开发者急需 100% 离线、不外传令牌的本地诊断工具。

## V0—V3 迭代与评审记录

- **V0**：完成历史 1,152 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 NEEDS_FIX：指出 Base64URL 未拒绝 length % 4 === 1 与非零填充比特、crit 未拦截非数组/空数组及未在 Header 中声明的扩展名、kid 未拦截绝对 Unix 路径、escapeHtml 未转义引号。
- **V3**：新增 b64urlDecodeToBytes 规范重编码比对、完善 RFC 7515 §4.1.11 crit 全分支校验、扩展 kid 匹配 ^/ 绝对路径并补齐引号 HTML 转义，Node VM 全部边界测试通过。

## 权威参照（≥ 3 项）

- [IETF RFC 7515 — JSON Web Signature (JWS)](https://datatracker.ietf.org/doc/html/rfc7515)
- [IETF RFC 8725 — JSON Web Token Best Current Practices](https://datatracker.ietf.org/doc/html/rfc8725)
- [OWASP JSON Web Token Cheat Sheet for Java / Web](https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_for_Java_Cheat_Sheet.html)
