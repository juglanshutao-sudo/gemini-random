# Accept-CH / PNA / Client Hints 响应头安全调试器

- **项目编号**：`accept-ch-pna-client-hints-debugger--gem42m9--p08`（批次 `20261231-gem-42m9` / 槽位 `P08`）
- **分类**：`C` — 真实运维安全与Web协议审计工具
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：是

## 项目简介

浏览器端 HTTP 响应头安全分析器，检查 Accept-CH 高熵指纹暴露、Private Network Access（PNA）预检放行、Vary 缓存键缺失及危险 CORS 组合。

## V0–V3 迭代与评审修复记录

- **V0**：历史全库 656 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成可运行实现、单元测试/数值验证与基准实验。
- **V2**：接受 1 名独立只读子智能体评审。
- **V3**：根据 Reviewer #2 意见新增 CORS-002 规则，对 Access-Control-Allow-Origin: null（尤其叠加 credentials: true）发出高危/严重告警。

## 权威参考资料

- [MDN Web Docs — Accept-CH & User-Agent Client Hints](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Accept-CH)
- [WICG Private Network Access Specification](https://wicg.github.io/private-network-access/)
- [MDN Web Docs — CORS & Access-Control-Allow-Origin](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS)
