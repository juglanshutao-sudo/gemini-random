# HTTP Range & Content-Range (RFC 9110 §14) 字节范围调试器

- **批次 / 槽位**：`20261231-gem-51w3` / `P08`
- **类别**：C · 真实需求安全配置审计与协议调试
- **状态**：已完成（V3）
- **独立评审数**：1
- **入口文件**：`index.html`

## 简介
离线解析 HTTP Range 请求头与 Content-Range 响应语义（206 Partial Content、416 Range Not Satisfiable、200 OK 语法回退）、重叠区间合并建议与 CVE-2011-3192 多段 Range DoS 拦截，全输出严格 HTML 转义。

## V3 独立评审修复与复验
修复独立评审 #1 检出的两项 [MED] 缺陷：禁止静默丢弃逗号间空范围项（如 bytes=,0-10 回退 200 OK），并以严格数字正则校验 totalLen 与 maxRanges 杜绝 NaN 绕过 DoS 上限。

## 权威参照
- [IETF RFC 9110 §14 — Range Requests](https://www.rfc-editor.org/rfc/rfc9110.html#name-range-requests)
- [MDN Web Docs — HTTP Range Requests & Content-Range](https://developer.mozilla.org/en-US/docs/Web/HTTP/Range_requests)
- [NVD CVE-2011-3192 — Apache HTTP Server Byte Range DoS](https://nvd.nist.gov/vuln/detail/CVE-2011-3192)
