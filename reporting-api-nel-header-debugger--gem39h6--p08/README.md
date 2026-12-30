# Reporting-Endpoints 与 NEL HTTP 响应头安全调试器

- **批次 / 槽位**：`20261231-gem-39h6` / `P08`
- **类别**：C（真实运维安全审计与协议调试工具）
- **入口文件**：`index.html`
- **独立评审**：1 人次（已完成 V0—V3 闭环）

## 项目摘要

纯离线 W3C Reporting API v1（Reporting-Endpoints）、Network Error Logging（NEL）与旧版 Report-To 响应头安全调试器，全量 textContent 防 XSS，检测非 HTTPS 上报端点、悬空 report_to 引用、失效 max_age 与过高采样率。

## 真实需求证据

现代浏览器安全监控依赖 Reporting-Endpoints 与 NEL 响应头联动，端点名拼写错配、非 HTTPS 收集器或沿用废弃 Report-To 都会导致安全与网络故障告警静默失效。

## V3 评审修复与复验

V2 独立评审确认 textContent 全链路防 XSS，同时指出 RFC 8941 分号参数误识别及原型污染风险（MINOR）；V3 改用 Object.create(null) 并剥离分号参数，Node vm 校验通过。

## 权威参照

- [W3C Reporting API Specification](https://w3c.github.io/reporting/)
- [W3C Network Error Logging (NEL) Specification](https://w3c.github.io/network-error-logging/)
- [MDN Web Docs — Reporting-Endpoints & NEL Headers](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Reporting-Endpoints)
