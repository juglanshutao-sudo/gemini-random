# Macaroon v2 二进制令牌解析与 Caveat 衰减安全调试器

- **项目编号**：`macaroon-v2-caveat-sec-debugger--gem92p7--p08`
- **批次号**：`20270101-gem-92p7`（槽位 `P08`）
- **分类**：C — 工程安全审计与开发者工具
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：1

## 项目概述与实测结果

纯浏览器离线 Macaroon v2 二进制解析与 10 项安全规则审计器（MAC-001 至 MAC-010），支持严格 EOF 签名长度校验、重复字段标签拒绝、已过期时间戳检测、WebCrypto HMAC-SHA256 链校验与全量 HTML 转义防 XSS。

## 真实需求证据

Fly.io、Lightning Network (LND) 与云权限系统广泛采用 libmacaroons v2 二进制令牌，运维与安全工程师在离线排障时常需解析 varint 字段结构、排查未衰减根令牌、过期 caveat 与通配权限风险。

## V0–V3 迭代记录

- **V0**：完成主题去重立项、真实参照调研与核心设计规格冻结。
- **V1**：实现完整可运行源码、自测/求解器/多种子基准实验并产出初始图表与数据。
- **V2**：组织 1 名独立子智能体评审，逐行核查算法保真度、安全边界与实验严谨性。
- **V3**：根据独立评审（NEEDS_FIX）完成 6 项安全加固：新增 escHtml() 消除审计输出 XSS 注入、严格校验 pos+sigLen===buf.length 拒绝尾随/截断字节、readSection() 拒绝重复字段标签、修复 MAC-008 通配符/admin 正则、MAC-005 增加历史过期时间检测并接入 WebCrypto HMAC-SHA256 校验；Node VM 回归验证全项通过。

## 真实权威参照

- [A. Birgisson et al., Macaroons: Cookies with Contextual Caveats for Decentralized Authorization (NDSS 2014)](https://research.google/pubs/macaroons-cookies-with-contextual-caveats-for-decentralized-authorization-in-the-cloud/)
- [libmacaroons — V2 Binary Serialization Format Specification](https://github.com/rescrv/libmacaroons/blob/master/doc/format.txt)
- [Fly.io Engineering — Macaroons: Escalated Quickly (Production Token Architecture)](https://fly.io/blog/macaroons-escalated-quickly/)
