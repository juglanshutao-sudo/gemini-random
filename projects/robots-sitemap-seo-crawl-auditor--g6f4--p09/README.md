# robots.txt, sitemap.xml & llms.txt Crawl Auditor CLI

- **Batch**: `20261230-g6f4` | **Slot**: `P09` | **Category**: `C`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/crawl_audit.py`
- **Reviewers**: 1 independent reviewer (Real-Demand CLI)
- **Visual Verification**: `not_applicable_cli`

## Summary
RFC 9309 robots.txt, XML sitemap, and llms.txt static auditor checking crawl-budget blocks, query-string URL mismatches, invalid lastmod dates, XXE/DTD payloads, and ReDoS wildcard traps.

## Core Mechanism
UTF-8 BOM stripping, consecutive wildcard collapse (ReDoS guard), RFC 9309 User-Agent prefix matching, query-string-preserving MAP006 cross-check, strict datetime.fromisoformat() validation, and DTD rejection.

## Verified V2/V3 Benchmark & Test Results
Unit tests PASS: verifies BOM handling, ReDoS wildcard collapse, RFC 9309 UA prefix matching, query-string preservation in MAP006, ISO date validation, and XML DTD rejection.

## Verified Real-World Demand Evidence
- https://github.com/python/cpython/issues/138907
- https://github.com/chrisakroyd/robots-txt-parser/issues

## Verified References
- https://github.com/thanvantuan/llms-txt-seo-auditor
- https://github.com/nzrsky/robotstxt
- https://github.com/itiden/check-sitemap
- https://github.com/maxaeo/llms-txt-validator
