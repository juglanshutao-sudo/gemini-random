# OAuth 2.0 PKCE (RFC 7636) 挑战码离线安全调试器

- **项目编号**：`rfc7636-pkce-oauth2-challenge-debugger--gem108f5--p08`
- **所属批次**：`20270102-gem-108f5`（P08 / 自托管与协议安全审计）
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成 · 1 名独立评审）

## 项目简介

纯离线零依赖 OAuth 2.0 PKCE (RFC 7636) 挑战码安全调试器，内置纯 JS 同步 FIPS 180-4 SHA-256、无填充 Base64URL、无模偏差拒绝采样 CSPRNG、恒定时间验签与 RFC 7636 Appendix B 标准向量一键校验。

## 真实需求证据

OAuth 2.0 / OAuth 2.1 移动端与 SPA 开发者在排查 invalid_grant、Base64URL 填充符误用、plain 降级攻击与低熵 code_verifier 时，常因担心泄露真实凭据而拒绝使用在线第三方编码工具，亟需纯离线、零依赖的 RFC 7636 标准向量校验调试器。

## V0–V3 迭代摘要

- **V0**：全历史 1,712 项目零重叠立项、权威参照调研与技术规格冻结。
- **V1**：核心源码实现、单元测试/穷举验证或 12 种子实验运行与图表生成。
- **V2**：1 名独立只读子智能体评审，输出缺陷清单与修复意见。
- **V3**：应用独立评审 MAJOR 修复：generateVerifier 改用无模偏差拒绝采样（b < 198）并移除不安全的 Math.random() 降级；render() 全面改用安全 DOM API（createElement/textContent）消除 innerHTML 注入面；空 expectedChallenge 正确显示 SKIP 与待验签提示；将 entropyOk 纳入 compliant 合规判定并拒绝未知 method。

## 权威参照

- [IETF RFC 7636: Proof Key for Code Exchange by OAuth Public Clients](https://datatracker.ietf.org/doc/html/rfc7636)
- [IETF OAuth 2.1 Authorization Framework Draft](https://datatracker.ietf.org/doc/html/draft-ietf-oauth-v2-1)
- [NIST FIPS 180-4: Secure Hash Standard (SHS)](https://csrc.nist.gov/publications/detail/fips/180/4/final)
