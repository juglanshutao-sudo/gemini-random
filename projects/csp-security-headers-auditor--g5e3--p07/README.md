# CSP & HTTP Security Headers Auditor CLI

- **Batch / Slot**: `20261230-g5e3` / `P07`
- **Category**: `C` (Real-Demand CLI)
- **Stage**: `V3` (`tests_passed: true`)
- **Entry Point**: `src/csp_auditor.py`
- **Visual Verification**: `not_applicable_cli`

## Overview

Offline Content-Security-Policy and HTTP security header auditor detecting unsafe-inline/eval, JSONP/AngularJS CDN bypass hosts (with port normalization), script-src-elem/attr gaps, blob:/filesystem: schemes, and weak HSTS.

## Core Mechanism

Case-insensitive CSP directive/keyword parser, empty directive ('none') handling without default-src fallback, script-src-elem/script-src-attr auditing, :port stripping on bypass hosts, and HSTS max-age >= 15768000 enforcement.

## Verified Results & Findings

Scores HTTP response header sets (0–100) with actionable severity findings for CSP Level 3 script directives, CDN bypass domains, missing frame-ancestors/object-src, and HSTS/XCTO/Referrer-Policy hygiene.

## V2 Adversarial Review Remediation

- Normalized CSP keywords and schemes case-insensitively and treated empty directives (e.g., script-src ;) as 'none' without falling back to default-src.
- Added script-src-elem and script-src-attr auditing plus blob:/filesystem: scheme warnings.
- Stripped :port suffixes before BYPASS_HOSTS matching and enforced HSTS max-age >= 15768000.

## How to Run & Verify

```bash
python3 -m unittest discover -s tests -v
```

## Verified Real-Demand Evidence (2023–2026)

- https://github.com/google/csp-evaluator/issues/61
- https://github.com/helmetjs/helmet/issues/454
- https://github.com/mdn/mdn-http-observatory/issues/682

## Verified References

- https://github.com/google/csp-evaluator
- https://github.com/mdn/mdn-http-observatory
- https://github.com/helmetjs/helmet
