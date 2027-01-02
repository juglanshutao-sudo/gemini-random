# Net-SNMP snmpd.conf Hardening & 2026 CVE Static Auditor (JSON + SARIF 2.1.0)

- **批次 / 槽位**: `20270102-g53c` / `P07`
- **类别**: `E` (真实需求实用工具)
- **版本状态**: `V3`（已完成独立对抗审查与复验）
- **自动化测试**: `2/2 unittest (-W error::ResourceWarning) + SARIF 2.1.0 rc=2`

## 项目简介
Zero-dependency static auditor for Net-SNMP snmpd.conf detecting default/weak v1/v2c communities, com2sec VACM mappings, wildcard agentAddress endpoints, weak rouser/rwuser secLevel, dangerous extend/sh/pass directives, and vulnerable 5.10 pre/rc versions (CVE-2026-151973, CVE-2026-151974).

## 核心发现与工程亮点
Flags 7/7 critical/high issues on insecure_snmpd.conf (rc=2, SARIF 2.1.0), parsing multi-endpoint agentAddress lines, com2sec VACM rules, default rouser authNoPriv, sh/pass exec vectors, and 5.10-pre1/rc1 version formats without false positives on mydefault/noauth_view.

## 公开可核验真实需求证据 (2026 CVE)
- **CVE-2026-151973** (https://nvd.nist.gov/vuln/detail/CVE-2026-151973): Net-SNMP 5.10.pre2 < 5.10.rc2 VACM access control drop.
- **CVE-2026-151974** (https://www.cve.org/CVERecord?id=CVE-2026-151974): Net-SNMP 5.10.pre1 < 5.10.rc2 nsExtendConfigTable remote code execution.

## 真实优秀参照项目与差距分析
- **[Net-SNMP snmpd.conf(5) Manual](https://net-snmp.sourceforge.io/docs/man/snmpd.conf.html)** — 差距分析：Directive manual without automated security auditing or 2026 CVE version range checks.
- **[nmap snmp-brute / snmp-info NSE](https://nmap.org/nsedoc/scripts/snmp-brute.html)** — 差距分析：Runtime network prober rather than offline pre-deployment config linter with SARIF output.
- **[OpenSCAP / ComplianceAsCode](https://github.com/ComplianceAsCode/content)** — 差距分析：Heavy SCAP framework lacking granular com2sec/extend/CVE-2026-151974 checks.

## 独立审查与 V2 修复摘要
R4 caught multi-endpoint agentAddress wildcard bypass, com2sec VACM omission, rouser default secLevel, sh/pass directives, 5.10-rc1 version syntax, and substring FPs; V2 fixed all findings and verified 2/2 unittests + SARIF rc=2.

详见 [`docs/review_log.md`](docs/review_log.md)。

## 快速运行与复现
```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -v
```
