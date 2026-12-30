# Clear-Site-Data 与 Referrer-Policy 响应头安全调试器

- **项目编号**: `clear-site-data-referrer-header-debugger--gem36e3--p08`（批次 `20261231-gem-36e3` / 槽位 `P08`）
- **分类**: C — 真实运维安全审计与协议调试工具
- **入口文件**: `index.html`
- **独立评审数**: 1

## 概述

纯本地 XSS 安全（textContent 渲染）解析 Clear-Site-Data 与 Referrer-Policy 响应头，支持 W3C 最后已识别令牌回退语义。

## V3 修订与复验

V2 独立评审确认 XSS 安全，指出 Referrer-Policy 应回退至最后一个已识别策略并补充 origin；V3 已修复并过 Node vm.Script 校验。

## 权威参照

- [W3C — Clear Site Data Specification](https://www.w3.org/TR/clear-site-data/)
- [W3C — Referrer Policy Specification](https://www.w3.org/TR/referrer-policy/)
- [MDN — Referrer-Policy Header](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Referrer-Policy)
