# RFC 9309 robots.txt & XML Sitemap Compliance Auditor CLI (`P06`)

- **Batch**: `20261230-gem-8a3c`
- **Category**: `C`
- **Entrypoint**: `robots_audit.py`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 1

## Overview
Zero-dependency RFC 9309 robots.txt parser and XML sitemap cross-auditor enforcing most-specific User-agent precedence, longest-match Allow/Disallow resolution, wildcard/end-anchor matching, and sitemap URL health checks.

## Real-Demand Evidence
SEO and web-platform teams routinely suffer accidental de-indexing when robots.txt rules contradict XML sitemap URLs during deploys; offline CI cross-checking prevents regressions before release.

## V2 → V3 Independent Review & Hardening
Reviewer B caught MAJOR non-RFC-9309 User-agent union/prefix hijacking, XML <image:loc> false positives, and $ anchor tie-breaking bug; all fixed in V3 with regression tests (3/3 tests PASS).

## References
- [RFC 9309 — Robots Exclusion Protocol](https://datatracker.ietf.org/doc/html/rfc9309)
- [Sitemaps.org XML Protocol Specification 0.9](https://www.sitemaps.org/protocol.html)
- [Google Search Central — How Google interprets the robots.txt specification](https://developers.google.com/search/docs/crawling-indexing/robots/robots_txt)
