# RFC 9460 SVCB/HTTPS DNS 记录解析与安全合规调试器

- **项目编号**：`svcb-https-rfc9460-dns-sec-debugger--gem65m8--p08`
- **所属批次**：`20261231-gem-65m8`（槽位 `P08`）
- **类别**：C · 真实需求安全审计、协议调试与工程工具
- **入口文件**：`index.html`
- **独立评审数**：1

## 项目简介

离线单页 RFC 9460 DNS SVCB/HTTPS 资源记录语法解析与安全合规调试器，支持 SvcPriority 别名/服务模式判定、alpn/no-default-alpn/port/ipv4hint/ipv6hint/ech/mandatory 参数解析、错误组合告警及严格 RFC 4291 IPv6 校验，全程使用 textContent/createTextNode 杜绝 XSS。

## 真实需求证据

随着 HTTP/3 (QUIC) 与 TLS ECH 在 CDN 和自建权威 DNS 中的普及，运维人员手写 HTTPS/SVCB 记录常出现 AliasMode 携带 SvcParams、mandatory 引用未知键或 ipv6hint 格式错误，需要离线零依赖的 RFC 9460 校验调试工具。

## 实测验证结果

5/5 预设记录全通过；Node VM RFC 4291 IPv6 11/11 正反例 100% 通过；零 innerHTML（XSS 安全）。

## V0—V3 迭代记录

- **V0**：完成历史 1,024 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 NEEDS_FIX (HIGH)：确认 5/5 预设用例与 XSS 安全编码合格，但指出 isValidIPv6 对 2001:::1、单冒号前导 :1:2:3:4:5:6:7:8 等非法地址存在放行漏洞。
- **V3**：已按 RFC 4291 彻底重写 isValidIPv6（严格拒绝 :::、孤立首尾冒号、超长组数并支持 IPv4 映射 ::ffff:192.0.2.1）；经 Node VM 11/11 组正反例边界测试 100% 通过。

## 参考资料

- [RFC 9460 — Service Binding and Parameter Specification via the DNS (SVCB and HTTPS RRs)](https://datatracker.ietf.org/doc/html/rfc9460)
- [RFC 4291 — IP Version 6 Addressing Architecture](https://datatracker.ietf.org/doc/html/rfc4291)
- [IETF Draft — TLS Encrypted Client Hello (ECH)](https://datatracker.ietf.org/doc/html/draft-ietf-tls-esni)
