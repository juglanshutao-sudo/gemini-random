# RFC 9440 Client-Cert / Client-Cert-Chain mTLS 头部离线解析与安全调试器

- **项目编号**：`rfc9440-client-cert-mtls-header-debugger--gem100x6--p08`
- **所属批次**：`20270102-gem-100x6`（槽位 `P08`，类别 `C · 工程安全审计与离线调试`）
- **入口文件**：`index.html`
- **独立评审人数**：1 名（已完成 V0—V3 迭代闭环）

## 项目简介

浏览器本地零外联 RFC 9440 mTLS HTTP 头部调试器，严格校验 RFC 8941 Structured Fields 字节序列格式、X.509 DER 规范长度编码、Client-Cert-Chain 空项/尾逗号及反向代理头注入风险。

## 真实需求证据

Envoy、HAProxy、Cloudflare 等反向代理全面转向 IETF RFC 9440 标准透传 mTLS 客户端证书，但开发与安全团队在排查非规范 DER 长度、SF 语法错误及多代理头伪造时缺乏离线单文件校验工具。

## V0—V3 迭代记录

- **V0**：完成全历史 1,584 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行自动化测试/12 种子基准实验。
- **V2**：组织 1 名独立只读子智能体完成代码、安全与实验统计评审。
- **V3**：应用 Reviewer-B（PASS_WITH_FIXES）修复：escapeHtml 补全单引号转义 &#39;、DER 长度解析强制规范短/长格式与无符号乘法，并新增 Client-Cert-Chain 尾逗号/空项与非标准 SF 参数告警；Node VM 深度校验全部通过。

## 权威参照

- [IETF RFC 9440: Client-Cert HTTP Header Field](https://www.rfc-editor.org/rfc/rfc9440)
- [IETF RFC 8941: Structured Field Values for HTTP](https://www.rfc-editor.org/rfc/rfc8941)
- [ITU-T X.690: ASN.1 Distinguished Encoding Rules (DER)](https://www.itu.int/rec/T-REC-X.690)
