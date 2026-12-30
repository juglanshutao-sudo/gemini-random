# Timing-Allow-Origin / Server-Timing / NEL 响应头安全诊断器

- **项目 ID**：`timing-allow-origin-nel-header-debugger--gem41k8--p08`
- **批次**：`20261231-gem-41k8`（槽位 `P08`）
- **分类**：C — 真实需求安全审计与协议诊断工具
- **入口文件**：`index.html`
- **独立评审数**：1
## 简介

纯前端零 XSS 风险 HTTP 可观测性响应头安全诊断器，静态检查 Timing-Allow-Origin 通配、Server-Timing 泄露内网 IP/SQL 片段、NEL 采样率越界/过高及 Report-To 明文 HTTP 上报端点。

## 真实需求证据

W3C Resource Timing、Server Timing 与 Network Error Logging 规范均专门设有 Security & Privacy 章节，警示过度放宽 TAO 或在 Server-Timing 中暴露内部拓扑会造成跨站侧信道与信息泄露。

## 迭代记录（V0–V3）

- **V0**：完成零重叠立项核查、权威参照调研与 `lab/coordination` 登记。
- **V1**：完成 `index.html` 核心实现与自动化测试/基准实验。
- **V2**：完成 1 名独立只读评审员代码/安全/统计审计。
- **V3**：V2 独立评审发现 Server-Timing 正则 10\. 会误报 dur=10.5（MAJOR）且未校验 NEL success_fraction [0,1] 边界；V3 收紧为完整私有 IPv4 正则并新增 NEL-004 范围检查，Node vm 回归测试通过。

## 权威参照

- [W3C Resource Timing — Timing-Allow-Origin](https://www.w3.org/TR/resource-timing/#sec-timing-allow-origin)
- [W3C Server Timing Specification](https://www.w3.org/TR/server-timing/)
- [W3C Network Error Logging (NEL)](https://www.w3.org/TR/network-error-logging/)
