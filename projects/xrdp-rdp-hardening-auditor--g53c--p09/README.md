# xrdp RDP Server Hardening & 2026 CVE Static Auditor (JSON + SARIF 2.1.0)

- **批次 / 槽位**: `20270102-g53c` / `P09`
- **类别**: `E` (真实需求实用工具)
- **版本状态**: `V3`（已完成独立对抗审查与复验）
- **自动化测试**: `2/2 unittest (-W error::ResourceWarning) + SARIF 2.1.0 rc=2`

## 项目简介
Zero-dependency static auditor for xrdp.ini detecting exposed wildcard ports (tcp://0.0.0.0:3389, [::]), weak security_layer/crypt_level, legacy SSL/TLS protocols, clipboard/drive redirection risks (cliprdr), and vulnerable xrdp versions (CVE-2026-32107, CVE-2026-33516, CVE-2026-42218).

## 核心发现与工程亮点
Flags 5/5 critical/high issues on insecure_xrdp.ini (rc=2, SARIF 2.1.0), parsing tcp:// and IPv6 [::] port URIs, applying last-wins ssl_protocols semantics, avoiding -TLSv1.1 negation false positives, and auditing [Channels] cliprdr/rdpdr exposure.

## 公开可核验真实需求证据 (2026 CVE)
- **CVE-2026-32107** (https://www.sentinelone.com/vulnerability-database/cve-2026-32107/): xrdp <= 0.10.5 privilege escalation vulnerability.
- **CVE-2026-33516** (https://nvd.nist.gov/vuln/detail/CVE-2026-33516): xrdp <= 0.10.5 capability out-of-bounds read.
- **CVE-2026-42218** (https://www.cve.org/CVERecord?id=CVE-2026-42218): xrdp <= 0.10.6 login timing username enumeration.

## 真实优秀参照项目与差距分析
- **[xrdp.ini(5) Official Manual](https://github.com/neutrinolabs/xrdp/blob/devel/docs/man/xrdp.ini.5.in)** — 差距分析：Configuration reference without automated hardening audit or 2026 CVE checks.
- **[rdp-sec-check](https://github.com/CiscoCXSecurity/rdp-sec-check)** — 差距分析：Active network RDP protocol prober rather than offline xrdp.ini static analyzer.
- **[CIS Ubuntu Linux Benchmark](https://www.cisecurity.org/benchmark/ubuntu_linux)** — 差距分析：Generic OS hardening guide lacking xrdp.ini channel/TLS/CVE-2026-42218 rules.

## 独立审查与 V2 修复摘要
R4 caught port=tcp://0.0.0.0:3389/[::] formats, last-wins ssl_protocols, -TLSv1.1 negation FP, and cliprdr channel check; V2 fixed all parser issues and verified 2/2 unittests + SARIF rc=2.

详见 [`docs/review_log.md`](docs/review_log.md)。

## 快速运行与复现
```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -v
```
