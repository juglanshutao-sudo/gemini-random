# HAProxy Configuration TLS & ACL Security Auditor CLI

- **批次 / 槽位**: `20261230-g9k4` / `P07`
- **类别 / 标签**: `C` / 真实需求
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/haproxy_audit.py`
- **独立评审**: 1 独立评审 (Real-Demand CLI)
- **视觉复验**: `not_applicable_cli`

## 项目简介

Offline HAProxy haproxy.cfg security auditor verifying TLS protocol floors, server SSL options, admin socket exposure, stats authentication, and non-zero timeout enforcement.

## 核心机制

Order-independent no-sslv3/10/11 TLS parsing, ssl-default-server-options & ssl-max-ver checks, TCP admin socket & stats admin if TRUE detection, mode 0600 & stats http-request auth support, and timeout 0 rejection.

## V2–V3 实测结果与验收结论

All V2 HAProxy config audit tests pass including order-independent TLS options, TCP admin socket checks, and timeout 0 rejection.

## V2 独立对抗评审整改摘要

- Made no-sslv3/no-tlsv10/no-tlsv11 checks order-independent and audited ssl-default-server-options and ssl-max-ver.
- Flagged TCP admin sockets, stats admin if TRUE, and timeout ... 0; accepted mode 0600 and stats http-request auth.

## 真实需求证据

- https://github.com/haproxy/haproxy/issues/3637
- https://github.com/haproxy/haproxy/issues/2988
- https://github.com/haproxy/haproxy/issues/2928
- https://github.com/haproxy/haproxy/issues/2306

## 参考项目与文献

- https://github.com/haproxy/haproxy
- https://www.haproxy.com/documentation/haproxy-configuration-manual/latest/
- https://gist.github.com/ndavison/4c69a2c164b2125cd6685b7d5a3c135b
