# W3C Subresource Integrity (SRI) 哈希生成与离线安全审计调试器

- **项目 ID**：`sri-integrity-hash-sec-debugger--gem58d1--p08`
- **所属批次**：`20261231-gem-58d1`（槽位 `P08`）
- **分类**：C · 自托管配置与前端安全离线审计工具
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）｜**独立评审人次**：`1`

## 项目简介

纯前端零依赖 W3C SRI 离线审计与哈希计算调试器，支持解析 HTML 中外部 `<script>`/`<link rel="stylesheet">` 标签并按 `SRI-001`~`SRI-005` 规则检查明文 HTTP、缺失/畸形 `integrity`、弱算法与缺失 `crossorigin="anonymous"`，内置 Web Crypto SHA-256/384/512 实时计算与安全输出转义。

## 真实需求证据

W3C SRI 规范与 MDN 安全实践指出，前端接入第三方 CDN 资源时遗漏 `integrity` 或 `crossorigin="anonymous"` 将直接暴露于供应链投毒攻击（如 Polyfill.io 事件），开发者亟需纯离线 SRI 审计与哈希核验工具。

## 实测与验收结果

- Node VM 回归验证：恶意 `<img/src=x/onerror=alert(1)>` 载荷被转义为 `&lt;img...`（零 DOM XSS）、HTML 注释内标签 0 误报、含 `data-note="a>b"` 标签完整解析 PASS。

## 迭代记录（V0 → V3）

- **V0**：完成历史 912 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 审核 FAIL（Critical）：(1) `renderAudit()` 直接拼接 `innerHTML` 存在 DOM XSS；(2) 未剥离 HTML 注释导致注释内标签误报；(3) 标签正则 `/<(script|link)\b[^>]*>/gi` 在引号属性含 `>` 时提前截断。
- **V3**：完整修复评审员 B 全部 3 项缺陷：新增 `escHtml()` 转义 `renderAudit()` 所有插值、在 `auditHtmlSri()` 扫描前剥离 `<!--[\s\S]*?-->` 注释、升级为引号感知标签正则；Node VM 回归验证 DOM XSS 转义、注释忽略与含 `>` 属性解析全部 PASS。

## 权威参照（≥ 3 项）

- [W3C Recommendation — Subresource Integrity (SRI)](https://www.w3.org/TR/SRI/)
- [MDN Web Docs — Subresource Integrity](https://developer.mozilla.org/en-US/docs/Web/Security/Subresource_Integrity)
- [OWASP Third Party Javascript Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Third_Party_Javascript_Management_Cheat_Sheet.html)
