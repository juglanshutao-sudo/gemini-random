# OAuth 2.0 Rich Authorization Requests (RFC 9396) authorization_details 调试审计器

- **项目编号**：`rar-rfc9396-oauth-authdetails-debugger--gem80c5--p08`（批次 `20270101-gem-80c5` / 槽位 `P08`）
- **类别**：Category C | **探索项目**：否 | **真实需求证据**：是 | **独立评审数**：1
- **入口文件**：`index.html`

## 项目简介
纯前端交互式 RFC 9396 (OAuth 2.0 RAR) authorization_details JSON 调试与安全审计器，检测必填 type、HTTPS locations、IPv6 [::1] 回环白名单、URL userinfo 凭证泄漏、敏感字段暴露及顺序无关重复项。

## 真实需求证据
开放银行、支付发起与细粒度 API 授权正广泛采用 RFC 9396 (RAR) authorization_details JSON 数组；缺失必填 type 字段、非 HTTPS 远程 locations、嵌入 URL 凭证、敏感密钥字段泄漏与重复对象是 OAuth 授权集成中的真实高发缺陷。

## V0–V3 迭代与复验记录
- **V0**：完成立项登记、需求/文献对照与最小可运行原型骨架搭建。
- **V1**：实现完整核心功能并完成首轮自动化测试与基准运行。
- **V2**：组织独立子智能体评审（共 1 名评审员）。
- **V3**：Reviewer-B 审阅结论 PASS_WITH_MINOR → V3 已将 [::1] 加入本地回环白名单、对 locations 排序实现顺序无关去重、扩展敏感键检测（id_token/client_assertion/secret_key/authorization/cookie/cvv/pin）并增加 URL userinfo 告警，Node VM 语法检查通过。

## 权威参照（≥ 3 项）
- [IETF RFC 9396 — OAuth 2.0 Rich Authorization Requests](https://datatracker.ietf.org/doc/html/rfc9396)
- [OpenID Financial-grade API (FAPI) 2.0 Security Profile](https://openid.net/specs/fapi-2_0-security-profile.html)
- [OAuth 2.0 Security Best Current Practice (RFC 9700)](https://datatracker.ietf.org/doc/html/rfc9700)
