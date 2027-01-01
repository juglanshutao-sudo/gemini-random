# OCSP (RFC 6960) 证书吊销响应与 TLS Must-Staple 离线安全调试器

- **项目 ID**：`ocsp-rfc6960-stapling-sec-debugger--gem94r9--p08`
- **批次**：`20270101-gem-94r9`（槽位 `P08` / 分类 `C - 安全配置审计与协议离线安全调试器`）
- **入口文件**：`index.html`
- **独立评审数**：1 名
- **真实需求证据**：HTTPS 站点运维与 PKI 安全工程师常因 OCSP Stapling 响应过期、缺少 nextUpdate、未装订 Must-Staple 或弱签名算法引发浏览器硬失败，亟需纯离线结构化与 ASN.1 DER Hex 调试器。

## 项目简介

纯前端离线解析 JSON 结构体与 ASN.1 DER Hex 格式的 OCSP 响应，执行 13 项 RFC 6960 / RFC 7633 / CA/B BR 安全审计（含响应状态、SHA-1/MD5 OID、id-kp-OCSPSigning EKU、Must-Staple、Nonce、吊销状态、时间窗倒置、未来生效与 DER 不定长拒绝）。

## V3 评审修复与复验记录

响应 Reviewer-B 评审修复：新增 escHtml() 全面转义 DOM 输出根除 XSS，校验非法 refTimeIso，扩展弱签名 OID 列表，补齐 empty responses / thisUpdate>now / nextUpdate<thisUpdate 规则并拒绝 DER 不定长编码 0x80，Node VM 全量复测通过。

## 权威参照

- [IETF RFC 6960: X.509 Internet Public Key Infrastructure Online Certificate Status Protocol (OCSP)](https://datatracker.ietf.org/doc/html/rfc6960)
- [IETF RFC 7633: X.509v3 Transport Layer Security (TLS) Feature Extension (Must-Staple)](https://datatracker.ietf.org/doc/html/rfc7633)
- [CA/Browser Forum Baseline Requirements for TLS Server Certificates](https://cabforum.org/working-groups/server/baseline-requirements/)
