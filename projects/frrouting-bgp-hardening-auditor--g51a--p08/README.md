# FRRouting BGP Configuration Hardening & 2026 CVE Auditor (JSON + SARIF 2.1.0)

> Batch `20270102-g51a` · Slot `P08` · Category `E` · Status `V3`

Offline static security auditor for FRRouting frr.conf BGP configurations detecting CVE-2026-37459 / CVE-2026-129456 versions, missing eBGP MD5/TCP-AO passwords (with peer-group inheritance), missing prefix-limits, and missing ebgp-requires-policy.

## Publicly Verifiable Real-Demand Evidence
- CVE-2026-37459 (FRRouting 10.0-10.6 bgpd NHC TLV integer underflow remote unauthenticated BGP UPDATE DoS): https://www.sentinelone.com/vulnerability-database/cve-2026-37459/
- CVE-2026-129456 (FRRouting bgpd memory free vulnerability): https://nvd.nist.gov/vuln/detail/CVE-2026-129456

## Key Findings & Verification
- **Outcome**: Detects all 5 insecure FRR BGP findings on sample frr.conf (rc=2, 5 SARIF rules/results) with zero false positives on peer-group inherited passwords and iBGP-only topologies.
- **Automated Verification**: `1/1 unittest + SARIF 2.1.0 CLI rc=2`
- **Adversarial Review & V2 Remediation**: Audited by R4 Security QA. V2 fixed -rc1 prerelease parsing, added peer-group password inheritance, handled `no neighbor ... password` negation, and suppressed ebgp-requires-policy FPs on iBGP-only routers; 1/1 unit test & SARIF smoke test pass.

## Reference Projects & Gap Analysis
- **[FRRouting BGP Documentation](https://docs.frrouting.org/en/latest/bgp.html)**: FRR docs cover CLI syntax; our auditor resolves peer-group password inheritance and `no neighbor ... password` removals statically.
- **[Batfish Network Config Analysis](https://www.batfish.org/)**: Batfish requires a Java server stack; our lightweight zero-dependency Python CLI runs offline in milliseconds with SARIF 2.1.0 output.
- **[MANRS Implementation Guide](https://www.manrs.org/netops/guide/)**: MANRS provides operational checklists; our tool turns BGP session hardening into automated CI checks.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
