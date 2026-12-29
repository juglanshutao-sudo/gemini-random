# EnvGuard CLI (`P05` · Batch `20261230-gem-9b2e`)

- **Category**: `C` | **Status**: `已完成 (V3)` | **Independent Reviews**: `1`
- **Entrypoint**: `envguard.py`
- **Real-Demand Evidence**: Developers routinely suffer production outages from missing .env keys and accidental API-key commits; lightweight offline pre-commit auditors prevent both without SaaS lock-in.

## Overview
Zero-dependency .env drift auditor and Shannon-entropy + regex secret leak detector with URL false-positive exclusion, inline comment stripping, --fail-on-placeholder, and JSON/Markdown output.

## V2 Independent Review & Fixes
V2 MAJOR FIX from Reviewer A: excluded non-secret *_URL keys and plain URLs from entropy false positives, stripped unquoted inline # comments, added --fail-on-placeholder and --format md|json; 3/3 tests PASS.

## References
- [dotenv-linter](https://github.com/dotenv-linter/dotenv-linter)
- [Gitleaks Secret Scanner](https://github.com/gitleaks/gitleaks)
- [TruffleHog](https://github.com/trufflesecurity/trufflehog)
