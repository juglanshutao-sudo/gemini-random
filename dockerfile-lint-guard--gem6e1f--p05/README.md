# Dockerfile Lint Guard CLI (`P05`)

- **Batch**: `20261230-gem-6e1f`
- **Category**: `C`
- **Entrypoint**: `dockerguard.py`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 1

## Overview
Zero-dependency Python CLI container security linter detecting unpinned :latest images (with --platform support), final-stage root execution, curl/wget piped to shell, uncleaned apt caches, remote ADD URLs, and hardcoded ENV secrets.

## Real-Demand Evidence
CI/CD pipelines frequently ship containers with unpinned :latest tags, root users, or leaked ENV secrets when teams lack heavyweight Haskell/Go linters in air-gapped environments (Hadolint has 10k+ GitHub stars; CIS Docker Benchmark Section 4).

## V2 → V3 Independent Review & Hardening
Reviewer B caught 5 bugs: FROM --platform=... flag misparsed as image, legacy ENV KEY value syntax missed, later USER root/0:0 reset missed, | /bin/sh bypassed pipe check, and inline comments inside backslash continuations merged. All 5 fixed in V3 with regression tests (3/3 tests PASS).

## References
- [Hadolint — Haskell Dockerfile Linter Rules](https://github.com/hadolint/hadolint)
- [Docker Official Best Practices for Writing Dockerfiles](https://docs.docker.com/build/building/best-practices/)
- [CIS Docker Benchmark Security Controls](https://www.cisecurity.org/benchmark/docker)
