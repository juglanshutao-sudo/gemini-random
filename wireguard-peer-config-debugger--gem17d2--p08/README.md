# WireGuard wg0.conf Peer 路由冲突与安全调试器

- **项目 ID**：`wireguard-peer-config-debugger--gem17d2--p08`
- **批次**：`20261230-gem-17d2`（槽位 `P08`）
- **类别**：`C` — DevSecOps 与工程安全审计
- **入口文件**：`index.html`
- **独立评审数**：1 名
## 项目简介

纯离线浏览器端 WireGuard wg0.conf 调试工具，使用 BigInt 精确解析 IPv4/IPv6 CIDR 冲突、同 Peer 重复路由、分流与全隧道（0.0.0.0/0, ::/0）告警及 32 字节 Base64 Curve25519 密钥校验。

## 真实需求证据

WireGuard 内核加密路由表（Cryptokey Routing）遇到重复 AllowedIPs 会静默丢弃前一个 Peer 的路由，而重叠子网与遗漏 PresharedKey 经常导致跨网段断流或全隧道泄露。

## V0–V3 迭代与独立评审闭环

- **V0**：零重叠查重（对照历史 256 项目）与 `lab/coordination` 登记。
- **V1**：完成核心功能实现、单元测试 / 数值校验与首轮实验运行。
- **V2（独立评审）**：独立评审 #1（MAJOR；XSS 防护 PASS）：V1 默认示例密钥 BBB/CCC/DDD 不满足 Curve25519 Base64 第 43 字符位约束导致加载即报错；IPv4 允许前导零；IPv6 被直接跳过未做冲突检测。
- **V3（修复复验）**：替换默认示例密钥为合法 32 字节 Curve25519 Base64 密钥；禁止 IPv4 前导零；新增 BigInt 128 位 IPv6 严格解析与冲突/::/0 全隧道检测、同 Peer 去重及分流/非预期重叠区分。

## 真实权威参照

- [Jason A. Donenfeld (2017) — WireGuard: Next Generation Kernel Network Tunnel (NDSS)](https://www.wireguard.com/papers/wireguard.pdf)
- [WireGuard Official Quick Start & Cryptokey Routing](https://www.wireguard.com/quickstart/)
- [wg(8) & wg-quick(8) Official Manual Pages](https://git.zx2c4.com/wireguard-tools/about/src/man/wg.8)
