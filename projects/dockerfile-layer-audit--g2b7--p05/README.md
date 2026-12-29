# Multi-Stage Dockerfile Cache-Busting, Layer-Bloat & Security Auditor (JSON/SARIF)

- **Batch / Slot**: `20261230-g2b7` / `P05`
- **Category**: `C` | **Exploration**: `False` | **Real-Demand**: `True`
- **Stage**: `V3` (Reviewed & Verified)
- **References**: hadolint/hadolint, wagoodman/dive, goodwithtech/dockle

## V2–V3 Review Fixes
Fixed out-of-order COPY lockfile line tracking for DLA005 and strict target path parsing for BuildKit --mount=type=cache.
