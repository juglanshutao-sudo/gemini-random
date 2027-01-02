# P08 · ACME RFC 8555 JWS 扁平信封与证书订单离线安全诊断器

- **项目 ID**: `acme-rfc8555-order-jws-sec-debugger--gem113k0--p08`
- **所属批次**: `20270102-gem-113k0` (`gem113k0`)
- **分类**: `C` — 真实工程安全审计与协议诊断工具
- **入口文件**: `acme_jws_debugger.py`
- **迭代阶段**: `V3`（已完成）
- **独立评审数**: `1`

## 项目简介

离线解码并诊断 RFC 8555 / RFC 8737 ACME JWS 扁平信封、订单与目录配置，覆盖 10 条协议安全规则（非法算法、jwk/kid 互斥与接口约束、Replay-Nonce、URL 绑定、私钥字段泄露、通配符禁 http-01/tls-alpn-01、订单过期/无时区、POST-as-GET 空载荷、明文目录与签名缺失）。

## 真实需求证据

真实生产痛点：自研 ACME 客户端与自动化证书签发流水线在对接 Let's Encrypt / Boulder / Pebble 时常出现 jwk/kid 混用、POST-as-GET 非空载荷、通配符证书误选 http-01/tls-alpn-01 或误把私钥字段 d 序列化进 JWS 头等协议安全故障。

## 迭代记录（V0–V3）

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（B）指出 5 项健壮性与协议覆盖问题（Needs-Fix）：非字典 jws/prot 崩溃、b64url 未拒绝非法字符与填充 '='、缺失 signature 校验、通配符未禁 tls-alpn-01、directory 明文 http:// 被 elif 遮蔽且复用 ACME-008。
- **V3**: 补齐严格 base64url 字符集校验、类型守卫、签名缺失检查 ACME-010、通配符 tls-alpn-01 禁止、独立目录明文规则 ACME-009、newAccount/revokeCert 的 jwk 约束及 naive 时间戳检查；全部 10 条规则与边界测试通过。

## 权威参照（≥3）

- [IETF RFC 8555 — Automatic Certificate Management Environment (ACME)](https://datatracker.ietf.org/doc/html/rfc8555)
- [IETF RFC 8737 — ACME TLS-ALPN-01 Challenge Extension](https://datatracker.ietf.org/doc/html/rfc8737)
- [IETF RFC 7515 — JSON Web Signature (JWS)](https://datatracker.ietf.org/doc/html/rfc7515)
