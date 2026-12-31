# SPIFFE ID 与 JWT-SVID 零信任身份离线安全调试器

- **项目编号**：`spiffe-svid-uri-sec-debugger--gem61g4--p08`（批次 `20261231-gem-61g4` · 槽位 `P08`）
- **分类**：C · 自托管基础设施与协议安全审计工具
- **入口文件**：`index.html`
- **独立评审数**：1
- **当前阶段**：V3（已完成）
- **真实需求证据**：云原生零信任架构（SPIRE / Istio / Envoy）落地过程中，开发者常因 `alg=none` 或空签名绕过、通配 `aud=*`、`..` 路径穿越或缺失 `exp`/`nbf` 窗口限制引发跨服务令牌重放与工作负载身份冒用。

## 项目概述

纯前端零依赖 SPIFFE ID URI 与 JWT-SVID 离线审计工具，严格对照 CNCF SPIFFE 规范校验 2048 字节上限、小写 `spiffe://`、Trust Domain 语法与点号边界、路径穿越（`.`/`..`/`//`/尾斜杠），以及 JWT-SVID 非对称算法白名单、空签名拦截、`sub`/`aud`/`exp`/`iat`/`nbf` 校验。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 960 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/基准验证与图表生成。
- **V2**：独立评审员 B 评定 PASS_WITH_FIXES：指出当 `alg` 非 `none` 但 JWT 第三段签名为空（`hdr.pay.`）时未被拦截；Trust Domain 正则允许 `spiffe://..` 或首尾点号；建议补充 `nbf` 与未来 `iat` 时间窗检查。
- **V3**：新增非 `none` 算法空签名段 `JWTSVID-003` 严重告警、收紧 Trust Domain 禁止首尾点及连续 `..`、新增 `JWTSVID-009` 检测未来 `nbf`/`iat`；经 Node VM 构造回归用例全部验证通过。

## 权威参考资料

- [CNCF SPIFFE Specification — The SPIFFE Identity and Verifiable Identity Document (SVID)](https://github.com/spiffe/spiffe/blob/main/standards/SPIFFE-ID.md)
- [CNCF SPIFFE Specification — The JWT SPIFFE Verifiable Identity Document](https://github.com/spiffe/spiffe/blob/main/standards/JWT-SVID.md)
- [RFC 7519 — JSON Web Token (JWT) Security Best Current Practices (RFC 8725)](https://datatracker.ietf.org/doc/html/rfc8725)
