# Regex Railroad & ReDoS Lab (`regex-railroad-lab--gem4c8d--p08`)

- **Batch**: `20261230-gem-4c8d` | **Slot**: `P08` | **Category**: `C` | **Status**: `已完成 (V3)`
- **Entrypoint**: `index.html` | **Independent Reviews**: `1`

## Overview

Offline interactive regex matcher and capture-group inspector featuring stack-based nested-quantifier ReDoS detection and a 150ms Blob Web Worker timeout sandbox.

## Real-Demand Evidence

Catastrophic regex backtracking (ReDoS) has caused major production outages (Cloudflare 2019, Stack Overflow 2016); developers need an offline regex tester that flags nested quantifiers and sandboxes execution against UI hangs (cf. regex101, regexper, safe-regex).

## References

- [regex101 — Interactive Regular Expression Debugger](https://regex101.com/)
- [OWASP — Regular Expression Denial of Service (ReDoS)](https://owasp.org/www-community/attacks/Regular_expression_Denial_of_Service_-_ReDoS)
- [Russ Cox — Regular Expression Matching Can Be Simple And Fast](https://swtch.com/~rsc/regexp/regexp1.html)

## V0–V3 Iteration & Independent Review Log

- **V0**: Initial architecture, claim registration on lab/coordination, and minimal runnable scaffold.
- **V1**: Complete core implementation, interactive UI/CLI, automated unit tests, and exploratory benchmarks.
- **V2**: Reviewer B verified XSS escaping and zero-length safety and flagged MAJOR nested-group ReDoS bypass (`((a)+)+`) and main-thread hangs; V2->V3 added stack-based nested-quantifier analyzer, 150ms Blob Web Worker timeout sandbox, and 200-match truncation indicator.
- **V3**: Applied all Critical/Major fixes, full regression suite PASS (10/10 Python suites + 7/7 HTML node --check), catalog & compliance verified.
