# Adversarial Review & V2 Remediation Log — P02 (smith-waterman-gotoh-affine-scaling-lab--g51a--p02)

- **Batch**: `20270102-g51a`
- **Stage**: V3 Finalized (`2027-01-02`)
- **Verification**: 2/2 unittest

## Independent Review Summary
Audited by 3 independent adversarial reviewers (R1 Algorithm, R2 Benchmark, R3 Visualization). V2 excluded linear-gap SW from affine ratio division, fixed homolog_90 length truncation, added strict gap-penalty/bool validation, and annotated triple-overlap 1.00 curves; 2/2 unit tests pass.

## Key Verified Outcome
At N=360 on 22bp indel bursts, exact Gotoh takes 47.93 ms; Gotoh Banded (w=16) runs 6.8x faster (7.06 ms) but loses 57% sensitivity (0.4295 affine ratio), whereas Gotoh X-Drop (X=18) runs 5.9x faster (8.06 ms) while retaining 0.9719 affine optimality.
