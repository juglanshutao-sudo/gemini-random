# Kamailio SIP Proxy Hardening & 2026 CVE Static Auditor (JSON + SARIF 2.1.0)

- **批次 / 槽位**: `20270102-g53c` / `P05`
- **类别**: `E` (真实需求实用工具)
- **版本状态**: `V3`（已完成独立对抗审查与复验）
- **自动化测试**: `3/3 unittest (-W error::ResourceWarning) + SARIF 2.1.0 rc=2`

## 项目简介
Zero-dependency Python static security auditor for kamailio.cfg detecting exposed SIP listeners, disabled TLS, missing pike flood protection, sipt/auth vulnerable version ranges (CVE-2026-159624, CVE-2026-108822), and TCP exhaustion misconfigurations with JSON and SARIF 2.1.0 output.

## 核心发现与工程亮点
Flags 5/5 critical/high misconfigurations on insecure_kamailio.cfg with exit code 2 and valid SARIF 2.1.0 (ruleIndex + severity mapping), while handling C-style /* */ comments, last-wins enable_tls, quoted/proto-less listen, and full-path loadmodule directives.

## 公开可核验真实需求证据 (2026 CVE)
- **CVE-2026-159624** (https://www.cve.org/CVERecord?id=CVE-2026-159624): Kamailio 6.1.0–6.1.6 auth module SHA-512 stack-based buffer overflow.
- **CVE-2026-108822** (https://nvd.nist.gov/vuln/detail/CVE-2026-108822): Kamailio <= 6.0.7 / 6.1.3 sipt module buffer overflow.

## 真实优秀参照项目与差距分析
- **[Kamailio Core Cookbook](https://www.kamailio.org/wikidocs/cookbooks/devel/core/)** — 差距分析：Reference syntax manual without automated security linting or 2026 CVE version checks.
- **[Sipvicious PRO / SIP Security Checklists](https://github.com/EnableSecurity/sipvicious)** — 差距分析：Active network scanner rather than offline CI/CD static config auditor with SARIF output.
- **[Lynis Security Auditing Tool](https://cisofy.com/lynis/)** — 差距分析：General Linux host auditor lacking deep Kamailio SIP module and directive semantics.

## 独立审查与 V2 修复摘要
R4 caught last-wins enable_tls bypass, /* */ block comments, quoted/proto-less listen, full-path loadmodule, and SARIF ruleIndex/level gaps; V2 fixed all parser edge cases and verified 3/3 unittests + SARIF 2.1.0 rc=2.

详见 [`docs/review_log.md`](docs/review_log.md)。

## 快速运行与复现
```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -v
```
