# Offline CORS & Preflight Policy Debugger (`cors-preflight-simulator--gem5d7b--p08`)

- **Batch**: `20261230-gem-5d7b` | **Slot**: `P08` | **Category**: `C`
- **Entrypoint**: `index.html` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `1`

## Summary
Offline WHATWG Fetch Standard CORS & OPTIONS preflight simulator diagnosing origin, credential, method, header, and CDN Vary: Origin failures with copy-ready fix headers.

## Real-World Demand Evidence
Real-world engineering demand: CORS preflight rejections (credentials+wildcard, Authorization header exclusion from '*', missing Vary: Origin) are among the most common frontend/API integration blockers.

## Independent Review & V3 Iteration
Reviewer B flagged case-insensitive Access-Control-Allow-Credentials check and silent merging of duplicate ACAO headers; both fixed in V3.

## References
- [WHATWG Fetch Standard — CORS Protocol](https://fetch.spec.whatwg.org/#http-cors-protocol)
- [MDN Web Docs: Cross-Origin Resource Sharing (CORS)](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS)
- [MDN Web Docs: Preflight Request](https://developer.mozilla.org/en-US/docs/Glossary/Preflight_request)
