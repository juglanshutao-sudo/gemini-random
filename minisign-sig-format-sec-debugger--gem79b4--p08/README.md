# Minisign (.minisig / .pub) 二进制格式离线解析与安全调试器

- **项目编号**: `minisign-sig-format-sec-debugger--gem79b4--p08`
- **所属批次**: `20270101-gem-79b4` (`P08`, 类别 `C`)
- **探索研发**: 否 | **真实需求证据**: 是 | **独立评审数**: 1

## 项目简介
纯本地零上传 Minisign 公钥与签名二进制格式解析与安全检查工具，严格校验 42B/74B/64B 载荷长度、小端 8B KeyID 一致性、ED vs Ed 预哈希算法标志及 Trusted Comment 时间戳格式。

## 真实需求证据
开源发行版与工具链（如 Zig、libsodium、dnscrypt-proxy）广泛采用 Minisign 验签，运维与安全审计人员常需离线排查 KeyID 不匹配、旧版非预哈希 Ed 降级、截断/畸形 Base64 与缺失可信时间戳等签名异常。

## 验证与运行方式
- 入口文件: `index.html`
- 验证命令: `Node.js VM 校验合法预设、风险预设、全零密钥拒收与畸形 Base64 拦截`

## V2 独立评审与 V3 修复复验
Reviewer-B 审阅结论 PASS_WITH_FIX → V3 已加入严格 Base64 正则与异常捕获、全零 KeyID/公钥/签名拒收、精确 4 行结构检查及 timestamp:\d{9,} 正则校验。

## 权威参照
- [Minisign Official Specification (Frank Denis)](https://jedisct1.github.io/minisign/)
- [Minisign GitHub Repository — Signature & Public Key Format](https://github.com/jedisct1/minisign)
- [RFC 8032 — Edwards-Curve Digital Signature Algorithm (EdDSA)](https://datatracker.ietf.org/doc/html/rfc8032)
