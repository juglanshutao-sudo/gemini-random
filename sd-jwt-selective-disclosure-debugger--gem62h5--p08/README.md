# RFC 9901 SD-JWT 选择性披露离线调试与校验器

- **项目编号**：`sd-jwt-selective-disclosure-debugger--gem62h5--p08`（批次 `20261231-gem-62h5` · 槽位 `P08`）
- **分类**：C · 真实需求安全配置审计与协议调试器
- **入口文件**：`index.html`
- **探索研发**：否 ｜ **真实需求证据**：是 ｜ **独立评审数**：1

## 项目摘要

零依赖浏览器端 RFC 9901 SD-JWT（Selective Disclosure JWT）离线解析、SHA-256 摘要校验、递归声明重构与 Key Binding JWT (KB-JWT) sd_hash 校验器。内置纯 JS SHA-256（7 组边界向量与 Node crypto 逐字节一致）与严格 Base64URL 尾比特检查，可拦截篡改/孤立披露、重复盐值、保留字注入与声明碰撞。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 976 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 NEEDS_FIX：指出 reconstruct 中若 _sd 先于同名明文键出现会漏报声明碰撞、KB-JWT 未拒绝 alg=none 或缺失 RFC 9901 §4.3 必选字段（iat/aud/nonce）、连续分隔符 ~~ 被 filter(Boolean) 静默丢弃、parseJwtSegment 未校验 header/payload 为普通 JSON 对象。
- **V3**：V3 完整修复上述全部 4 项安全校验缺陷，并通过 Node VM 专项回归套件验证：合法预设通过、~~ 空段报错、逆序声明碰撞拦截、KB-JWT alg=none 与缺失 iat/aud/nonce 全部精准报错。

## 权威参照

- [IETF RFC 9901 — Selective Disclosure for JSON Web Tokens (SD-JWT)](https://www.rfc-editor.org/rfc/rfc9901)
- [IETF RFC 7515 — JSON Web Signature (JWS)](https://www.rfc-editor.org/rfc/rfc7515)
- [NIST FIPS 180-4 — Secure Hash Standard (SHA-256)](https://csrc.nist.gov/publications/detail/fips/180/4/final)
