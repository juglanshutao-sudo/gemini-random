# Set-Cookie（__Host-/SameSite）与 Sec-Fetch-* CSRF 安全调试器

- **项目 ID**：`sec-fetch-set-cookie-header-debugger--gem38g5--p08`
- **所属批次**：`20261231-gem-38g5`（槽位 `P08`，类别 `C` — 真实运维安全审计与协议调试工具）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`index.html`
- **独立评审**：1 名独立只读评审员

## 项目简介
纯本地零请求审计 Set-Cookie（Secure/HttpOnly/SameSite/__Host-/__Secure- 前缀约束）与 W3C Fetch Metadata（Sec-Fetch-Site/Mode/Dest）跨站 CSRF 与嵌入风险，全程 textContent 防 XSS。

## 真实需求证据
现代浏览器已全面支持 __Host- Cookie 前缀与 Sec-Fetch-* 防御 CSRF，安全与后端工程师日常需要离线快速验证会话头与元数据策略。

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 1 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：V2 独立评审确认 XSS 安全 PASS，指出非法 SameSite 值未告警且跨站嵌入漏检 object/embed；V3 增补 CK-SS-INV 枚举校验并覆盖 iframe/object/embed，通过 Node vm.Script 语法复验。

## 权威参照
- [IETF RFC 6265bis — HTTP State Management Mechanism (Cookies)](https://datatracker.ietf.org/doc/html/draft-ietf-httpbis-rfc6265bis)
- [W3C Fetch Metadata Request Headers Specification](https://www.w3.org/TR/fetch-metadata/)
- [MDN Web Docs — Set-Cookie](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie)
