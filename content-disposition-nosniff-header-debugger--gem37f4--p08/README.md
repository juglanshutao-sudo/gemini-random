# Content-Disposition 与 nosniff 下载安全响应头调试器

- **项目 ID**：`content-disposition-nosniff-header-debugger--gem37f4--p08`
- **所属批次**：`20261231-gem-37f4`（槽位 `P08`，类别 `C` — 真实运维安全审计与协议调试工具）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`index.html`
- **独立评审**：1 名独立只读评审员

## 项目简介
纯本地零外部请求调试 HTTP 文件下载安全响应头（Content-Disposition、X-Content-Type-Options: nosniff、X-Frame-Options/CSP），检测 inline 活跃内容 XSS、百分号编码路径遍历与冲突重复响应头。

## 真实需求证据
用户上传文件下载接口若缺少 attachment 与 nosniff，极易因 SVG/HTML/XML 渲染触发存储型同源 XSS；前端与安全团队日常需快速复核 RFC 6266 响应头合规性。

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 1 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：V2 独立评审指出 filename* 百分号编码（..%2F）可绕过遍历检查、引号内分号切分异常、重复头未告警及缺少 .xhtml/.xml；V3 增加安全 decodeURIComponent 解码、引号感知分号拆分、HDR-DUP 冲突检测与 .xhtml/.xml 规则，全程 textContent 防 XSS 并通过 Node vm.Script 校验。

## 权威参照
- [RFC 6266 — Use of the Content-Disposition Header Field in HTTP](https://datatracker.ietf.org/doc/html/rfc6266)
- [MDN Web Docs — X-Content-Type-Options](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/X-Content-Type-Options)
- [OWASP File Upload & Download Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html)
