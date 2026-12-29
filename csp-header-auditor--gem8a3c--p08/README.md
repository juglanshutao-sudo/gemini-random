# Offline HTTP Security Headers & CSP Policy Auditor (`P08`)

- **Batch**: `20261230-gem-8a3c`
- **Category**: `C`
- **Entrypoint**: `index.html`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 1

## Overview
100% client-side offline HTTP response header & multi-CSP policy auditor grading CSP, HSTS, X-Content-Type-Options, clickjacking defenses, and Referrer-Policy with CSP2/3 nonce/hash awareness and hardened baseline generation.

## Real-Demand Evidence
Security engineers auditing internal/staging web apps behind corporate VPNs cannot use public online header scanners (Mozilla Observatory / SecurityHeaders.com) and need an offline client-side CSP auditor.

## V2 → V3 Independent Review & Hardening
Reviewer B caught MAJOR multi-CSP header comma-joining corruption, case-sensitive directive value bypass ('UNSAFE-INLINE'), and false positives on 'unsafe-inline' paired with nonces/hashes; all fixed in V3 and verified with node --check.

## References
- [W3C Content Security Policy Level 3 Specification](https://www.w3.org/TR/CSP3/)
- [Google CSP Evaluator](https://csp-evaluator.withgoogle.com/)
- [MDN Web Docs — HTTP Observatory & Security Headers](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CSP)
