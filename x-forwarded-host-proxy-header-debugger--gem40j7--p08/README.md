# RFC 7239 Forwarded 与 X-Forwarded-* 代理头欺骗调试器

- **项目编号**：`x-forwarded-host-proxy-header-debugger--gem40j7--p08`
- **批次 / 槽位**：`20261231-gem-40j7` / `P08`
- **类别**：`C`（安全配置静态审计与协议调试工具）
- **入口文件**：`index.html`
- **独立评审人次**：1

## 项目简介

离线交互式 HTTP 代理头安全调试器，解析 Host、X-Forwarded-Host/Proto/For 与 RFC 7239 Forwarded，检测主机头投毒、HTTPS 降级、多跳首端内网/回环 IP 伪造及双协议族优先级冲突。

## 迭代记录（V0—V3）

- **V0**：完成零重叠核查与 `lab/coordination` 登记。
- **V1**：完成核心实现与自动化测试/基准实验。
- **V2**：完成 1 名独立只读评审员深度审查。
- **V3**：V2 独立评审 MAJOR：发现 RFC 7239 引号参数与多跳后段参数漏检、XF-003 漏检 RFC 1918 私网与 ::ffff:127.*；V3 采用 matchAll 全跳带引号正则修复并扩展私网检测，JS 语法复验通过。

## 权威参照

- [IETF RFC 7239 — Forwarded HTTP Extension](https://datatracker.ietf.org/doc/html/rfc7239)
- [PortSwigger Web Security Academy — HTTP Host Header Attacks](https://portswigger.net/web-security/host-header)
- [MDN Web Docs — X-Forwarded-Host & X-Forwarded-For](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Forwarded)
