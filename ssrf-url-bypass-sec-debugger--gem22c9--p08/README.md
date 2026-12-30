# SSRF 服务端请求伪造 URL 绕过离线安全调试器

- **项目 ID**：`ssrf-url-bypass-sec-debugger--gem22c9--p08`
- **所属批次**：`20261230-gem-22c9`（槽位 `P08`）
- **分类**：C — 安全审计与配置治理
- **定位与评审**：含真实需求证据（1 名独立评审）
- **入口文件**：`index.html`

## 项目简介

纯离线 SSRF URL 绕过检测与规范化解析调试器，识别危险协议（gopher/file/dict）、@ 权威混淆、百分号编码与空字节、全角点号、FQDN 尾点、IPv4 十/八/十六进制与缩写变形、完整展开/十六进制映射 IPv6 及云元数据端点。

## 真实需求证据

SSRF 长期位列 OWASP Top 10，攻击者频繁利用非标准 IP 编码、IPv6 映射地址与解析器差异绕过黑名单访问 AWS/GCP 云元数据接口，离线调试工具可辅助安全团队验证 URL 规范化逻辑。

## 运行与验证

在浏览器打开 `index.html` 即可离线检测与剖析各类 SSRF URL 绕过载荷。

## V0–V3 迭代记录

- **V0**：完成历史 336 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-22c9。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #1 确认 DOM XSS 零隐患，同时发现 2 个 MAJOR 缺陷：尾点域名（localhost.）、百分号编码主机（%31%32%37.0.0.1）、全角点号及完整展开 IPv6（[0:0:0:0:0:ffff:127.0.0.1]）存在漏报；且 parseIPv4Int 对非法八进制 09 误解析为 0。
- **V3**：重构 parseNumToken 严格区分八进制与十进制，补齐尾点剥离、百分号与空字节解码、全角点归一化及完整 8 组 IPv6 展开与十六进制映射 IPv4 解析，Node.js 语法校验 PASS。

## 权威参照

- [OWASP — Server-Side Request Forgery Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)
- [PortSwigger Web Security Academy — SSRF Bypass Techniques](https://portswigger.net/web-security/ssrf)
- [WHATWG URL Standard — Host Parsing & IPv4/IPv6 Normalization](https://url.spec.whatwg.org/#host-parsing)
