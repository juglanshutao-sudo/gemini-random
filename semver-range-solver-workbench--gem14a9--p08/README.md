# SemVer 2.0.0 & npm Caret/Tilde Range Resolver Workbench

- **Project ID**: `semver-range-solver-workbench--gem14a9--p08`
- **Batch**: `20261230-gem-14a9` | **Slot**: `P08` | **Category**: `C (工程审计与开发工具)`
- **Entrypoint**: `index.html` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `1`
## Overview

Interactive offline SemVer 2.0.0 & npm range solver workbench supporting strict SemVer parsing (rejecting numeric leading zeros), ^/~ comparator expansion, partial/x-ranges (1.2.x, ^1.2, ~1), prerelease isolation, XSS-safe rendering, and highest-matching version selection.

## Real-Demand Evidence

Frontend and Node.js engineers debugging dependency lockfiles frequently need to verify exact npm SemVer 2.0.0 comparator expansions (^0.x, ~1.2, 1.2.x, || unions, prerelease isolation) offline without installing external packages.

## V0 → V3 Iteration Log

- **V0**: Verified 0% overlap against 208 historical projects; registered claim on `lab/coordination`.
- **V1**: Built runnable `index.html` prototype and passed initial unit/syntax verification.
- **V2**: Audited by 1 independent read-only subagent reviewer(s).
- **V3**: Added escHtml() across all dynamic DOM output (fixing DOM XSS), tightened SemVer regex to reject numeric leading zeros (e.g. 01.2.3), added partial/x-range expansion (1.2.x, ^1.2, ~1), rejected empty || clauses, and replaced internal -0 prerelease bound hack with explicit excludePre flag.

## Authoritative References

- [Semantic Versioning 2.0.0 Specification](https://semver.org/spec/v2.0.0.html)
- [npm node-semver Range Grammar & Prerelease Semantics](https://github.com/npm/node-semver#ranges)
- [Cargo SemVer Compatibility Rules](https://doc.rust-lang.org/cargo/reference/semver.html)
