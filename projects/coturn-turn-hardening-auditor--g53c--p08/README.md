# Coturn TURN/STUN Server Hardening & 2026 CVE Static Auditor (JSON + SARIF 2.1.0)

- **批次 / 槽位**: `20270102-g53c` / `P08`
- **类别**: `E` (真实需求实用工具)
- **版本状态**: `V3`（已完成独立对抗审查与复验）
- **自动化测试**: `2/2 unittest (-W error::ResourceWarning) + SARIF 2.1.0 rc=2`

## 项目简介
Zero-dependency static auditor for Coturn turnserver.conf detecting exposed telnet CLI (CVE-2026-146839), --mobility DoS (CVE-2026-68555), OAuth GCM risk (CVE-2026-43994), missing SSRF denied-peer-ip ranges, missing TLS cert/pkey, and --no-auth misconfigurations with JSON and SARIF 2.1.0 output.

## 核心发现与工程亮点
Flags 8/8 high/critical findings on insecure_turnserver.conf (rc=2, SARIF 2.1.0), properly evaluating boolean toggles (no-cli=0, mobility=false), CLI-style flags (--no-auth), full private/link-local SSRF denied-peer-ip coverage, and TLS cert/pkey presence.

## 公开可核验真实需求证据 (2026 CVE)
- **CVE-2026-146839** (https://www.cve.org/CVERecord?id=CVE-2026-146839): Coturn < 4.19.0 telnet CLI use-after-free vulnerability.
- **CVE-2026-68555** (https://www.sentinelone.com/vulnerability-database/cve-2026-68555/): Coturn 4.15.0 --mobility memory exhaustion DoS.
- **CVE-2026-43994** (https://nvd.nist.gov/vuln/detail/CVE-2026-43994): Coturn < 4.10.0 OAuth GCM stack buffer overflow.

## 真实优秀参照项目与差距分析
- **[Coturn turnserver.conf Reference](https://github.com/coturn/coturn/blob/master/examples/etc/turnserver.conf)** — 差距分析：Annotated example config without automated SSRF/CVE/TLS policy verification.
- **[Trickle ICE / WebRTC STUN-TURN Tester](https://webrtc.github.io/samples/src/content/peerconnection/trickle-ice/)** — 差距分析：Connectivity tester only; does not audit server-side SSRF peer blocks or telnet CLI exposure.
- **[Mozilla Observatory / SSL Labs](https://www.ssllabs.com/)** — 差距分析：HTTP/TLS endpoint scanners that cannot inspect offline TURN server configs.

## 独立审查与 V2 修复摘要
R4 caught no-cli=0/mobility=false boolean handling, --no-auth CLI syntax, partial denied-peer-ip SSRF bypass, and missing cert/pkey checks; V2 fixed all issues and passed 2/2 unittests + SARIF rc=2.

详见 [`docs/review_log.md`](docs/review_log.md)。

## 快速运行与复现
```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -v
```
