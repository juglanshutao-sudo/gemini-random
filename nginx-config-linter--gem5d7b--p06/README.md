# Offline Nginx Configuration Security & Best-Practice Linter CLI (`nginx-config-linter--gem5d7b--p06`)

- **Batch**: `20261230-gem-5d7b` | **Slot**: `P06` | **Category**: `C`
- **Entrypoint**: `nginx_lint.py` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `1`

## Summary
AST-based offline Nginx configuration linter detecting alias off-by-slash traversal, add_header inheritance traps, weak TLS protocols, autoindex, and missing HSTS.

## Real-World Demand Evidence
Real-world engineering demand: Nginx alias off-by-slash path traversal vulnerabilities and silent add_header inheritance drops inside nested location/if blocks are recurring production security incidents.

## Independent Review & V3 Iteration
Reviewer B found missed add_header drops in if blocks, broken http->server header inheritance, case-sensitive ssl check, and # truncation inside URLs; all fixed in V3 (3/3 tests PASS).

## References
- [Nginx Pitfalls and Common Mistakes (Official Docs)](https://www.nginx.com/resources/wiki/start/topics/tutorials/config_pitfalls/)
- [Gixy: Static Nginx Configuration Analyzer](https://github.com/yandex/gixy)
- [Mozilla SSL Configuration Generator (Nginx)](https://ssl-config.mozilla.org/)
