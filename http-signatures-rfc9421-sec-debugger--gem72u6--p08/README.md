# HTTP Message Signatures (RFC 9421) 离线安全审计与规范签名基调试器

- **批次 / 槽位**：`20261231-gem-72u6` / `P08`
- **分类**：C · 自托管配置与协议离线安全审计工具
- **状态**：已完成（`V3`）
- **独立评审数**：1 名
- **入口文件**：`index.html`

## 项目简介

纯浏览器离线 RFC 9421 HTTP 消息签名安全调试器，支持多签名 Dictionary 拆分、组件参数（如 ;sf）保留、规范 Signature Base 重构、Signature 标签与 :base64: 字节序一致性校验、重放窗口（created/expires/nonce）、Content-Digest 覆盖与弱算法审计。

## 真实需求证据

金融支付、Open Banking 与 Webhook API 逐步迁移至 IETF RFC 9421，工程团队在联调 Signature Base 规范化与防重放参数（<=300s、nonce、content-digest）时缺乏离线零外泄调试工具。

## 实测验证结果

Node VM 自测通过：hardened=100, vuln=0, multi_sig14_caught=OK。

## 独立评审与 V3 修复记录

- **V2 独立评审**：独立评审员 B 评 PASS_WITH_FIXES：指出单条正则无法解析多签名逗号分隔 Signature-Input、未保留组件参数（如 ;sf）、@path 未剥离 #fragment、alg 检查区分大小写且未校验 Signature 头部标签与 :base64: 语法匹配。
- **V3 修复与复验**：实现引号/括号感知的 Dictionary 拆分器、保留组件参数、剥离 @path 中 #fragment、扩展大小写不敏感弱算法集并新增 SIG-014 校验 Signature 标签与 :base64: 语法，Node VM 自测全通过。

## 参考资料

- [IETF RFC 9421 — HTTP Message Signatures](https://www.rfc-editor.org/rfc/rfc9421)
- [IETF RFC 8941 — Structured Field Values for HTTP](https://www.rfc-editor.org/rfc/rfc8941)
- [IETF RFC 9530 — Digest Fields (Content-Digest)](https://www.rfc-editor.org/rfc/rfc9530)
