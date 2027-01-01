# Review & Remediation Log — P16 (20270102-g52b)

## Independent Adversarial Review (R5 Studios & Systems QA)
- **[P0]** `__eq__` ignored build metadata per SemVer 2.0.0 while `__hash__` included it, violating Python's `a == b => hash(a) == hash(b)` contract.
- **[P1]** Missing hyphen (`1.2.3 - 2.3.4`) and wildcard (`*`, `1.x`, `1.2.*`) range support; empty range strings were not rejected; `>=` allowed cross-tuple prerelease matches; regex `$` accepted trailing `\n`.

## V2 Remediation & Verification
- Aligned `__hash__` to exclude `build` metadata (matching `__eq__`), added hyphen and wildcard range parsers, rejected empty ranges, enforced NPM-style same-tuple prerelease matching, and switched parser regex to `\Z`.
- Verified via `python3 -W error::ResourceWarning -m unittest`.
