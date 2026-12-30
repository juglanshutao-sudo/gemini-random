# Offline .env & Dotenv Secret Leak, Entropy & Placeholder Guard CLI

- **Project ID**: `env-dotenv-secret-guard--gem11d4--p07`
- **Batch**: `20261230-gem-11d4` (`P07`, Category `C`)
- **Entrypoint**: `dotenv_guard.py`
- **Independent Reviews**: 1

## Overview
Zero-dependency pre-commit CLI scanning .env files for hardcoded cloud/API tokens, embedded credentials in any URI scheme (scheme://user:pass@host), high-entropy secrets, and production debug flags while minimizing false positives on quoted comments and true placeholders.

## Real-Demand Evidence
Engineering teams require lightweight offline pre-commit guards to prevent accidental commits of .env secrets, database/broker URI credentials, and production DEBUG=true flags without sending code to external scanners.

## V0–V3 Iteration Log
- **V0**: Verified 0% overlap against 160 historical projects; registered claim on lab/coordination and branched batch/20261230-gem-11d4 from main.
- **V1**: Built runnable dotenv_guard.py prototype, passed initial syntax/unit tests.
- **V2**: Completed 1 independent read-only subagent review(s) auditing logic, security/edge cases, and statistical fairness.
- **V3**: CRITICAL V2 fix: generalized EMBEDDED_CRED_URL_RE to any scheme://user:pass@host, fixed your_.* placeholder bypass, added quote + trailing # comment parser, handled export\t, and expanded known token prefix patterns.

## Authoritative References
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
- [GitHub Secret Scanning Patterns Documentation](https://docs.github.com/en/code-security/secret-scanning/about-secret-scanning)
- [The Twelve-Factor App — III. Config](https://12factor.net/config)
