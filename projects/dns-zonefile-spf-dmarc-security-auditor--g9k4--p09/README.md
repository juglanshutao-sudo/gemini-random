# DNS Zonefile SPF, DKIM & DMARC Security Auditor CLI

- **批次 / 槽位**: `20261230-g9k4` / `P09`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/dns_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline RFC 1035 DNS zonefile auditor checking SPF lookup/open-CIDR limits, DMARC policy/pct/duplicate records, and weak RSA DKIM key lengths.

## 核心机制

RFC 1035 multiline parenthesized record unfolding, per-owner SPF/DMARC tracking, ip4:0.0.0.0/0 & ip6:::/0 detection, default k=rsa DKIM <350-char key audit, and DMARC pct=0 & duplicate _dmarc detection.

## V2–V3 实测结果与验收结论

All V2 DNS zonefile audit tests pass including RFC 1035 multiline records, per-owner SPF/DMARC tracking, open CIDRs, and weak DKIM keys.

## V2 独立对抗评审整改摘要

- Fixed BLOCKER RFC 1035 multiline (...) unfolding and added per-owner SPF/DMARC record tracking.
- Added ip4:0.0.0.0/0, ip6:::/0, default k=rsa DKIM <350 base64 char check, DMARC pct=0, and duplicate _dmarc checks.

## 真实需求证据

- https://github.com/domainaware/checkdmarc/issues/142
- https://github.com/rspamd/rspamd/issues/4996
- https://github.com/internetstandards/Internet.nl/issues/1336
- https://github.com/cisagov/trustymail/issues/140

## 参考项目与文献

- https://github.com/Logihertz-Systems-OPC-Pvt-Ltd/lh-dns-guardian
- https://github.com/sr00t3d/cpanel-dns-audit
- https://github.com/sajidhussainraza/dns-security-checker
- https://dmarc.ai/academy/spf-record-best-practices-for-modern-email-security/
