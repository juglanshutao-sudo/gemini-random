# HTTP Digest 认证 (RFC 7616) 报文解析与安全调试器

- **项目编号**：`http-digest-rfc7616-auth-sec-debugger--gem67p1--p08`（20261231-gem-67p1 / P08）
- **分类**：C · 真实需求安全审计、协议调试与工程工具
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成，独立评审：1 名）

## 项目简介

纯前端零依赖 RFC 7616 HTTP Digest Authentication 协议调试与安全审计器，支持 WWW-Authenticate 质询头与 Authorization 响应头解析、纯 JS MD5 与 WebCrypto SHA-256/SHA-512-256 的 HA1/HA2/response 实时复算验签，以及 11 条协议降级/重放/URI 失配安全审计规则。

## 真实需求证据

工业摄像头（ONVIF/RTSP）、SIP 网关与老旧内网 API 仍大量使用 HTTP Digest 认证，工程师常在排查 MD5 降级、缺失 qop、nc 计数器格式错误与反代 URI 失配时缺乏离线可控的 RFC 7616 验签与审计工具。

## 实测验证指标

- RFC 7616 官方 `Mufasa` SHA-256 与 MD5 测试向量验签 100% 匹配
- `WWW-Authenticate` 零误报与缺失 `nc` 检测 Node VM 回归通过

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,056 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 PASS_WITH_MINOR：核验 RFC 7616 官方 Mufasa SHA-256 与 MD5 测试向量 100% 匹配，指出 DIG-007 与 DIG-010 未限定 Authorization 头部导致对 WWW-Authenticate 质询误报，且 qop 启用但缺失 nc 时未触发 DIG-008。
- **V3**：为 DIG-007、DIG-008、DIG-010 统一加入 parsed.headerType === 'Authorization' 守卫，并补齐 qop 启用下缺失/空 nc 的 DIG-008 告警，Node VM 复验通过。

## 权威参考资料

- [IETF RFC 7616 — HTTP Digest Access Authentication](https://datatracker.ietf.org/doc/html/rfc7616)
- [IETF RFC 2069 — An Extension to HTTP: Digest Access Authentication (Legacy)](https://datatracker.ietf.org/doc/html/rfc2069)
- [MDN Web Docs — HTTP Authentication & Digest Scheme](https://developer.mozilla.org/en-US/docs/Web/HTTP/Authentication)
