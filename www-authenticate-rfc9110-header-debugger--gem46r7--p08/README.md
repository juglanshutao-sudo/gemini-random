# WWW-Authenticate（RFC 9110）HTTP 认证响应头安全调试器

- **项目编号**：`www-authenticate-rfc9110-header-debugger--gem46r7--p08`（批次 `20261231-gem-46r7` · 槽位 `P08`）
- **分类**：C · 真实运维安全配置审计器与 Web 协议调试器
- **状态**：已完成（V0–V3，独立评审 1 份）
- **入口文件**：`index.html`

## 项目概述

纯浏览器离线解析多 Challenge 的 WWW-Authenticate 响应头（Basic/Digest/Bearer/Negotiate/NTLM），审计明文降级、MD5 弱算法、缺 qop/nonce、重复参数与未闭合引号。

## V3 独立评审修复记录

V3 增加 RFC 9110 token68 解析支持（如 Negotiate oYG2AA==）、未闭合引号诊断（WA-009）与 Digest 缺失 nonce 检测（WA-008），Node VM 全量通过。

## 权威参照（References）

- [IETF RFC 9110: HTTP Semantics — Section 11.6.1 WWW-Authenticate](https://www.rfc-editor.org/rfc/rfc9110#section-11.6.1)
- [IETF RFC 7616: HTTP Digest Access Authentication](https://www.rfc-editor.org/rfc/rfc7616)
- [IETF RFC 6750: OAuth 2.0 Bearer Token Usage](https://www.rfc-editor.org/rfc/rfc6750)
