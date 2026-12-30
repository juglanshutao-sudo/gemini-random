# Offline HTTP CORS Header Policy & Origin Reflection Security Auditor CLI

- **Project ID**: `cors-header-policy-auditor--gem11d4--p05`
- **Batch**: `20261230-gem-11d4` (`P05`, Category `C`)
- **Entrypoint**: `cors_audit.py`
- **Independent Reviews**: 1

## Overview
Zero-dependency offline CLI auditing raw HTTP response headers for CORS misconfigurations: wildcard + credentials, null origin reflection, untrusted origin reflection, duplicate ACAO headers, overly broad Expose-Headers, and localhost/HTTPS downgrade bypasses.

## Real-Demand Evidence
AppSec and API platform engineers need offline CI/CD lint checks against CORS misconfigurations (origin reflection, null origin trust, wildcard+credentials, localhost.evil.com prefix bypasses) before gateway deployment.

## V0–V3 Iteration Log
- **V0**: Verified 0% overlap against 160 historical projects; registered claim on lab/coordination and branched batch/20261230-gem-11d4 from main.
- **V1**: Built runnable cors_audit.py prototype, passed initial syntax/unit tests.
- **V2**: Completed 1 independent read-only subagent review(s) auditing logic, security/edge cases, and statistical fairness.
- **V3**: MAJOR V2 security hardening: replaced startswith('http://localhost') bypass with urlparse().hostname check, audited all duplicate ACAO headers, enforced exact comma-token '*' matching, and normalized trailing slashes on --request-origin.

## Authoritative References
- [WHATWG Fetch Standard — CORS Protocol](https://fetch.spec.whatwg.org/#http-cors-protocol)
- [MDN Web Docs — Cross-Origin Resource Sharing (CORS)](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS)
- [PortSwigger Web Security Academy — CORS Vulnerabilities](https://portswigger.net/web-security/cors)
