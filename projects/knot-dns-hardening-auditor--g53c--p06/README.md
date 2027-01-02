# Knot DNS Authoritative Server Hardening & CVE-2026-156850 Static Auditor (JSON + SARIF 2.1.0)

- **批次 / 槽位**: `20270102-g53c` / `P06`
- **类别**: `E` (真实需求实用工具)
- **版本状态**: `V3`（已完成独立对抗审查与复验）
- **自动化测试**: `2/2 unittest (-W error::ResourceWarning) + SARIF 2.1.0 rc=2`

## 项目简介
Zero-dependency static auditor for Knot DNS knot.conf detecting exposed AXFR/IXFR ACLs, missing RRL rate-limiting, root privilege execution, leaked version banners, and vulnerable Knot DNS versions (<3.5.10, 3.6.0-3.6.1 per CVE-2026-156850) with JSON and SARIF 2.1.0 output.

## 核心发现与工程亮点
Flags 5/5 misconfigurations on insecure_knot.conf (exit code 2, SARIF 2.1.0 with error/warning/note levels), with section-aware YAML parsing for multi-line ACL address lists, user:group root checks, and strict version: off/none matching.

## 公开可核验真实需求证据 (2026 CVE)
- **CVE-2026-156850** (https://nvd.nist.gov/vuln/detail/CVE-2026-156850): Knot DNS < 3.5.10 and 3.6.0 < 3.6.2 knot_dname_wire_check compression pointer CPU DoS.

## 真实优秀参照项目与差距分析
- **[Knot DNS Official Documentation](https://www.knot-dns.cz/docs/latest/html/)** — 差距分析：Configuration reference without automated security policy verification or SARIF CI integration.
- **[knotc conf-check](https://www.knot-dns.cz/docs/latest/html/man_knotc.html)** — 差距分析：Validates syntax only, not security posture (wildcards, missing RRL, root group, CVE versions).
- **[CIS BIND DNS Benchmark](https://www.cisecurity.org/benchmark/bind)** — 差距分析：Targets BIND9 syntax rather than Knot DNS YAML configuration blocks.

## 独立审查与 V2 修复摘要
R4 caught section-unaware parsing, multi-line YAML ACL address lists, user: knot:root privilege miss, and version: offline false positive; V2 implemented section-aware parser and passed 2/2 unittests + SARIF rc=2.

详见 [`docs/review_log.md`](docs/review_log.md)。

## 快速运行与复现
```bash
python3 -W error::ResourceWarning -m unittest discover -s tests -v
```
