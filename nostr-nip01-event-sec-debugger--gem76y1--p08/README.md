# Nostr NIP-01 Event 规范序列化与安全调试器

- **批次与槽位**：`20270101-gem-76y1` / `P08`
- **类别**：C（协议安全与离线调试工具）
- **状态**：已完成（V0–V3）
- **独立评审数**：1
## 项目概述

纯前端零依赖 Nostr NIP-01 事件离线审计与规范 SHA-256 ID 计算器（NST-001~NST-010），内置纯 JS SHA-256 校验、NIP-04/NIP-42/可寻址事件规则检查、明文中继检测与 nsec1 私钥泄露拦截。

## 真实需求证据

Nostr 客户端与中继开发中常遇到 NIP-01 规范化 JSON 哈希不匹配、误用已弃用 NIP-04 (kind 4) 私信、NIP-42 AUTH 缺失/空 challenge、明文 ws:// 中继与 nsec1 私钥意外泄露到内容或标签中。

## 验证与复验结果

Node VM 自动化校验通过：规范 ID 重算与官方向量一致，V3 回归测试确认顶层 null JSON 零崩溃、ws://localhost.evil.com 与空字符串 NIP-42 relay/challenge 均被准确拦截。

## V3 独立评审修复记录

响应独立评审建议：(1) runAudit 增加顶层非对象/null/数组防崩溃守卫；(2) NST-008 收紧回环正则阻止 ws://localhost.evil.com 绕过；(3) NST-005 要求 NIP-42 relay/challenge 非空白字符串；(4) escHtml 补全引号转义并收紧 nsec1 边界匹配。

## 权威参照（≥3）

- [Nostr NIP-01: Basic Protocol Flow Description](https://github.com/nostr-protocol/nips/blob/master/01.md)
- [Nostr NIP-42: Authentication of Clients to Relays](https://github.com/nostr-protocol/nips/blob/master/42.md)
- [Nostr NIP-19: bech32-encoded entities (nsec/npub)](https://github.com/nostr-protocol/nips/blob/master/19.md)
