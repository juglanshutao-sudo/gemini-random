# Independent Adversarial Review — P02 (`bloom-vs-cuckoo-vs-xor-filter-bench--g3c9--p02`)

- **Reviewers**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Audit Scope**: Implementation correctness, baseline fairness, edge-case counterexamples, and regression coverage.

## Key Findings (Wave 2 Audit)
1. **Fairness Reviewer**: Noted 8-bit Cuckoo (~1.5%–1.9% FPR) was compared against ~0.39% FPR Bloom/Xor8 without a matched-FPR Cuckoo baseline, and single-run latency had timer jitter.
2. **Math/Code Reviewer**: Caught partial-eviction corruption when Cuckoo `insert()` hits `max_kicks` without rollback, 4-bit counter underflow risk after saturation in `CountingBloomFilter.delete()`, and correlated hash mixing in `Xor8Filter._hashes()`.
3. **Stats/Counterexamples Reviewer**: Caught `CuckooFilter.theoretical_fpr` assuming 100% occupancy instead of occupancy-aware `1 - (1 - alpha / (2^f - 1))^(2b)`.

## V2 Remediation Applied
- Added `Cuckoo11b(MatchedFPR)` baseline and 5-repeat median negative query latency.
- Implemented rollback-safe eviction trail in `CuckooFilter.insert()`, sticky saturation (`== 15`) guard in `CountingBloomFilter.delete()`, and independent SplitMix64 hash words in `Xor8Filter`.
- Updated `CuckooFilter.theoretical_fpr` to occupancy-aware formula and regenerated `results/filter_pareto.png` (visually verified via `view_file`).

## Post-Fix Verification
- Automated test suite (`python3 -m unittest discover -s tests -v`): **PASS**
- Visual check status: `verified_via_view_file`
