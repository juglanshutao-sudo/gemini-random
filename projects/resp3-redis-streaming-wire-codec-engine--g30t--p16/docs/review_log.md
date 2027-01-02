# Adversarial Review & V2 Remediation Log — P16 (`resp3-redis-streaming-wire-codec-engine--g30t--p16`)

- **Batch**: `20261231-g30t`
- **Reviewers**: 1 independent systems & interactive QA reviewer (R5)
- **Final Verification**: All automated `unittest` checks passing (`V3`).

## Reviewer Findings & V2 Remediations

### R5 (Systems & Interactive QA)
- Flagged negative `|` attribute count acceptance, CRLF injection in `SimpleError`, `TypeError` on unhashable Set/Map members, and missing recursion/size DoS caps.
- **V2 Fix**: Added strict validation for negative attribute lengths, CRLF rejection in encoders, fallback container preservation for unhashable Set/Map entries, and `max_depth`/`max_bulk_len` limits.
