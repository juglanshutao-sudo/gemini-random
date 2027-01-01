# RFC 7800 JWT Proof-of-Possession (cnf) 离线安全调试器

- **项目编号**：`rfc7800-jwt-cnf-pop-sec-debugger--gem96t2--p08`
- **所属批次**：`20270101-gem-96t2` (`gem96t2` · `P08`)
- **类别**：`C` — 真实安全配置审计与协议离线调试器
- **入口文件**：`index.html`
- **阶段与状态**：`V3` · `已完成`
- **独立评审人数**：`1` 名

## 项目概述

100% 本地离线运行的 RFC 7800 / RFC 8705 (mTLS x5t#S256) / RFC 9449 (DPoP jkt) JWT 持有证明确认声明（cnf）安全调试器：覆盖 CNF-000~CNF-008 规则，检测私钥字段泄露、明文对称 oct 密钥、jku HTTP/内网 SSRF、指纹格式错误、多确认法歧义、alg=none 与异常有效期。

## V0–V3 迭代记录

- **V0**：完成全历史 1,520 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验并生成初始图表。
- **V2**：组织 3 名独立只读子智能体评审，逐行核查算法保真度、安全边界与实验统计严谨性。
- **V3**：响应独立评审 Reviewer-B（REVISE_REQUIRED）：修复 findingsBox innerHTML 未转义导致的 DOM XSS（新增 escHtml 全量转义）、以 TextEncoder/TextDecoder 替换废弃 escape/unescape、校验 Header/Payload 纯对象、扩展 172.16-31/127.*/0.0.0.0/IPv6 ULA SSRF 检测并补充 exp<=iat 校验，Node VM 复验全部通过。

## 真实权威参照

- [IETF RFC 7800: Proof-of-Possession Key Semantics for JSON Web Tokens (JWTs)](https://datatracker.ietf.org/doc/html/rfc7800)
- [IETF RFC 8705: OAuth 2.0 Mutual-TLS Client Authentication and Certificate-Bound Access Tokens](https://datatracker.ietf.org/doc/html/rfc8705)
- [IETF RFC 9449: OAuth 2.0 Demonstrating Proof of Possession (DPoP)](https://datatracker.ietf.org/doc/html/rfc9449)
