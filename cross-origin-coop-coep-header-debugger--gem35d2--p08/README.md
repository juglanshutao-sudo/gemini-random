# COOP / COEP / CORP 跨源隔离与 SharedArrayBuffer 响应头调试器

- **项目编号**：`cross-origin-coop-coep-header-debugger--gem35d2--p08`
- **批次与槽位**：`20261231-gem-35d2` / `P08`（类别 C：真实需求安全配置审计与协议调试工具）
- **入口文件**：`index.html`
- **独立评审份数**：1
## 摘要

纯前端 XSS 安全响应头审计工具，解析 Cross-Origin-Opener-Policy、Cross-Origin-Embedder-Policy 与 Cross-Origin-Resource-Policy（含 Structured Field 参数与重复头告警），即时判定 crossOriginIsolated 就绪状态。

## 真实需求证据

WebAssembly 多线程与 SharedArrayBuffer 强制要求浏览器进入 crossOriginIsolated 状态，前端工程师常因 COOP/COEP 组合或 report-to 参数误配导致隔离失效。

## 迭代记录（V0—V3）

- **V0**：零重叠立项与协调分支登记。
- **V1**：核心代码实现、自动化验证与基准实验。
- **V2**：独立评审员 #2 检出 1 个 MAJOR（未剥离 ;report-to="..." 等 Structured Field 参数导致合法隔离头误判失效）与 1 个 MINOR（重复头静默覆盖）。
- **V3**：在 parseHeaders 中剥离 Structured Field 分号参数并输出重复响应头告警，保持全量 textContent XSS 安全并通过 Node vm.Script 校验。

## 权威参照

- [MDN Web Docs — Cross-Origin-Opener-Policy (COOP)](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Cross-Origin-Opener-Policy)
- [MDN Web Docs — Cross-Origin-Embedder-Policy (COEP)](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Cross-Origin-Embedder-Policy)
- [web.dev — Making your website cross-origin isolated](https://web.dev/articles/coop-coep)
