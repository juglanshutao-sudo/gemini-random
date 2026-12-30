# Subresource Integrity (SRI) HTML Tag Auditor & WebCrypto Hash Generator

- **Project ID**: `sri-subresource-integrity-lab--gem11d4--p08`
- **Batch**: `20261230-gem-11d4` (`P08`, Category `C`)
- **Entrypoint**: `index.html`
- **Independent Reviews**: 1

## Overview
Self-contained offline HTML5 + WebCrypto workbench auditing external <script> and <link> tags (including protocol-relative // URLs and modulepreload) for missing/malformed SRI hashes and crossorigin attributes, plus local SHA-256/384/512 digest generation.

## Real-Demand Evidence
Frontend security teams need quick browser-local SRI auditing and SHA-384 hash generation to mitigate CDN supply-chain compromises (e.g., Polyfill.io-style script tampering) without third-party hash websites.

## V0–V3 Iteration Log
- **V0**: Verified 0% overlap against 160 historical projects; registered claim on lab/coordination and branched batch/20261230-gem-11d4 from main.
- **V1**: Built runnable index.html prototype, passed initial syntax/unit tests.
- **V2**: Completed 1 independent read-only subagent review(s) auditing logic, security/edge cases, and statistical fairness.
- **V3**: MAJOR V2 fix: flagged protocol-relative // URLs, enforced exact per-algorithm Base64 lengths (sha256=44, sha384=64, sha512=88), strictly validated crossorigin values, added preload/modulepreload, and added crypto.subtle guard.

## Authoritative References
- [W3C Subresource Integrity (SRI) Recommendation](https://www.w3.org/TR/SRI/)
- [MDN Web Docs — Subresource Integrity](https://developer.mozilla.org/en-US/docs/Web/Security/Subresource_Integrity)
- [W3C Web Cryptography API Specification](https://www.w3.org/TR/WebCryptoAPI/)
