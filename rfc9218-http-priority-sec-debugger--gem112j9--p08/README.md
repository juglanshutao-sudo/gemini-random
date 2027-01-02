# RFC 9218 HTTP/2 & HTTP/3 Priority 请求头安全与流饥饿交互调试器

- **项目编号**：`rfc9218-http-priority-sec-debugger--gem112j9--p08`
- **所属批次**：`20270102-gem-112j9`（槽位 `P08`）
- **分类**：`C` — 离线安全审计与配置调试工具
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：`1`

## 项目简介

纯前端 RFC 9218 / RFC 8941 Structured Fields Dictionary 解析与流调度安全调试器，实时校验 u=0..7 紧迫度与 i 增量标志合法性、检测多路非增量 u=0 流导致的带宽饥饿/HoL DoS 风险，并可视化模拟 FIFO/Round-Robin 调度顺序。

## 真实需求证据

HTTP/2 与 HTTP/3（QUIC）广泛采用 RFC 9218 Extensible Prioritization Scheme 替代旧式依赖树，CDN 边缘与反向代理工程师需要快速诊断非法 Structured Field 语法以及恶意客户端批量发送 u=0 非增量请求引发的队头阻塞与带宽饥饿攻击。

## 迭代记录（V0–V3）

- **V0**：完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**：1 名独立评审（B）给出 PASS_WITH_FIXES（含高危项）：指出表格渲染使用 tr.innerHTML 拼接用户输入存在 DOM XSS 风险；此外需支持 RFC 8941 带引号逗号切分、;param=val 参数剥离及 indexOf('|') 避免截断。
- **V3**：彻底移除 innerHTML 改为 createElement + textContent 杜绝 DOM XSS；实现引号感知 splitRfc8941Members() 与 stripRfc8941Params() 及 indexOf('|')，Node VM 回归验证全部通过。

## 权威参照（≥3）

- [IETF RFC 9218 — Extensible Prioritization Scheme for HTTP](https://datatracker.ietf.org/doc/html/rfc9218)
- [IETF RFC 8941 — Structured Field Values for HTTP](https://datatracker.ietf.org/doc/html/rfc8941)
- [Cloudflare Blog — Better HTTP/3 Prioritization for a Faster Web](https://blog.cloudflare.com/better-http-3-prioritization-for-a-faster-web/)
