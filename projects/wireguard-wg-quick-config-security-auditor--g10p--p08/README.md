# WireGuard wg-quick Configuration Security Auditor CLI

- **批次 / 槽位**: `20261230-g10p` / `P08`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/wg_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline WireGuard wg-quick INI configuration auditor catching IPv4/IPv6 full-tunnel leaks without egress kill switches, missing PresharedKey, all-zero 32-byte keys, invalid PersistentKeepalive, and plaintext DNS leaks.

## 核心机制

Strict ipaddress.ip_network parsing for 0.0.0.0/0 and ::/0 full-tunnel detection (eliminating regex word-boundary bypass), case-insensitive egress nft/iptables kill-switch verification, all-zero key rejection, and PersistentKeepalive=0 validation.

## V2–V3 实测结果与验收结论

All V2 WireGuard wg-quick audit tests pass including IPv6 ::/0 full-tunnel detection, lowercase nft egress kill-switch rules, all-zero key rejection, and PersistentKeepalive=0.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER ::/0 regex word-boundary bypass by validating AllowedIPs CIDRs via ipaddress.ip_network.
- Upgraded kill-switch detection to case-insensitive egress nft/iptables rules (eliminating lowercase nft FP and INPUT-only FN), rejected all-zero 32-byte keys and PersistentKeepalive=0.

## 真实需求证据

- https://github.com/wg-easy/wg-easy/issues/2171
- https://github.com/wg-easy/wg-easy/issues/1927
- https://github.com/angristan/wireguard-install/issues/538
- https://github.com/angristan/wireguard-install/issues/474

## 参考项目与文献

- https://manpages.ubuntu.com/manpages/resolute/man8/wg-quick.8.html
- https://github.com/pirate/wireguard-docs
- https://github.com/jstokke/wireguard-doctor
- https://github.com/angristan/wireguard-install
