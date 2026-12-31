# Branca Token (XChaCha20-Poly1305) 离线结构解析与安全审计调试器

- **项目编号**：`branca-token-xchacha-sec-debugger--gem64k7--p08`
- **所属批次**：`20261231-gem-64k7`（槽位 `P08`）
- **分类**：C · 真实需求安全审计、协议调试与工程工具
- **状态**：已完成（V3）
- **入口文件**：`index.html`

## 项目概述

纯前端零依赖 Branca Token 离线结构拆解与安全审计器，严格保留前导零的 Base62 编解码，检测 BRN-001 至 BRN-008 共 8 项帧结构/版本/TTL/时钟偏移/Nonce 香农熵与 Poly1305 Tag 风险。

## 真实需求证据

相比 JWT，采用对称加密 AEAD 的 Branca Token（0xBA 版本字节 + 32-bit 时间戳 + 192-bit XChaCha20 Nonce + Poly1305 Tag）缺乏像 jwt.io 那样即开即用的离线帧检查工具，开发者难以快速排查全零 Nonce、时钟偏移、过期 TTL 与帧截断缺陷。

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 1,008 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：独立评审员 B 评 PASS_WITH_FIXES：指出 err.message 直接写入 innerHTML 存在 DOM XSS 风险、Base62 编解码丢失前导 0x00 字节（导致 0x00 篡改版本误报 BRN-001 而非 BRN-002），且 TTL=0 被 || 3600 覆盖。
- **V3**：已新增 escHtml() 转义所有错误与审计输出消除 DOM XSS；修正 Base62 编解码严格保留前导 0x00/'0'；修复 TTL=0 合法解析；经 Node VM 实测 valid=0、bad=BRN-003/005/008、前导 0x00 精准触发 BRN-002 且 XSS 转义通过。

## 参考资料

- [Branca Specification — Authenticated and Encrypted API Tokens (XChaCha20-Poly1305)](https://github.com/tuupola/branca-spec)
- [RFC 8439 — ChaCha20 and Poly1305 for IETF Protocols](https://datatracker.ietf.org/doc/html/rfc8439)
- [draft-irtf-cfrg-xchacha — XChaCha: eXtended-nonce ChaCha and AEAD_XChaCha20_Poly1305](https://datatracker.ietf.org/doc/html/draft-irtf-cfrg-xchacha)
