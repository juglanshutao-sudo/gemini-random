# SemVer 2.0.0 Parser, Precedence Engine & NPM-Style Range Resolver

**Batch**: `20270102-g52b` | **Slot**: `P16` | **Category**: `G` | **Status**: `V3`

## Overview
Zero-dependency SemVer 2.0.0 parser, precedence comparator, and NPM-style range resolver supporting caret (`^`), tilde (`~`), hyphen (`A - B`), wildcard (`*`, `1.x`, `1.2.*`), comparator sets, OR (`||`), prerelease isolation, and max-satisfying resolution.

## Key Result
Satisfies SemVer 2.0.0 precedence and Python eq/hash contracts (ignoring build metadata in both) while supporting full caret, tilde, hyphen, wildcard, and prerelease range resolution.

## Reference Projects & Gap Analysis
- [Semantic Versioning 2.0.0 Specification](https://semver.org/) — *Gap*: Defines version grammar and precedence; our engine implements full range resolution (`^`, `~`, hyphen, wildcard, `||`) on top of strict SemVer 2.0.0.
- [node-semver (npm/node-semver)](https://github.com/npm/node-semver) — *Gap*: JavaScript reference resolver; our zero-dependency Python engine brings NPM-style range syntax with strict Python hash/equality semantics.
- [Python packaging.version (PEP 440)](https://packaging.pypa.io/en/stable/version.html) — *Gap*: Implements PEP 440 rather than strict SemVer 2.0.0 + NPM caret/tilde/hyphen ranges.

## Verification & Adversarial Review Summary
- **Verification**: unittest (-W error::ResourceWarning) PASS
- **Review Summary**: Audited by R5 Studios & Systems QA. V2 fixed __eq__ vs __hash__ contract violation on build metadata, added hyphen and wildcard range support, empty-range rejection, cross-tuple prerelease guard in >=, and strict \Z newline rejection; unittest passes.
- **Detailed Log**: See [`docs/review_log.md`](docs/review_log.md)
