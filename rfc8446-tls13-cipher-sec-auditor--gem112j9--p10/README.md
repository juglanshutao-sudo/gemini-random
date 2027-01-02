# RFC 8446 TLS 1.3 密码套件与握手配置离线安全审计器 CLI

- **项目编号**：`rfc8446-tls13-cipher-sec-auditor--gem112j9--p10`
- **所属批次**：`20270102-gem-112j9`（槽位 `P10`）
- **分类**：`C` — 离线安全审计与配置调试工具
- **入口文件**：`audit_tls13.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：`1`

## 项目简介

零依赖纯 Python RFC 8446 TLS 1.3 离线配置审计工具，解析 Nginx/HAProxy/OpenSSL 风格配置片段，核查弃用协议（SSLv3/TLS 1.0/1.1）、IANA TLS 1.3 密码套件（标出 64 位认证标签 TLS_AES_128_CCM_8_SHA256 与非标/弱套件）、0-RTT Early-Data 重放防护（RFC 8470）、密钥交换曲线组（X25519/P-256/P-384）及 HSTS max-age>0。

## 真实需求证据

TLS 1.3（RFC 8446）与 0-RTT（RFC 8470）已成为现代 HTTPS 网关标配，实际生产配置中高频出现遗留 TLSv1/1.1、误启 64-bit tag 套件 CCM_8、开启 ssl_early_data on 却未转发 Early-Data 防重放头、或误配 HSTS max-age=0 等高危配置缺陷。

## 迭代记录（V0–V3）

- **V0**：完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**：1 名独立评审（B）给出 PASS_WITH_FIXES：指出未在正则审计前剥离 # 注释行（导致注释掉的 TLSv1 误报、注释掉的 HSTS 漏报）、带引号协议名未剥离引号、HSTS max-age=0 被放行、Early-Data 子串匹配过宽及 docstring 提及未实现的 OCSP。
- **V3**：新增引号感知 strip_comments() 预处理、剥离协议引号与大写归一化套件名、要求 HSTS max-age>0、严格匹配 proxy_set_header/http-request set-header Early-Data、修正 docstring，回归自测全通过（bad=0, good=100）。

## 权威参照（≥3）

- [IETF RFC 8446 — The Transport Layer Security (TLS) Protocol Version 1.3](https://datatracker.ietf.org/doc/html/rfc8446)
- [IETF RFC 8470 — Using Early Data in HTTP](https://datatracker.ietf.org/doc/html/rfc8470)
- [Mozilla SSL Configuration Generator & Guidelines](https://ssl-config.mozilla.org/)
