# Independent Adversarial Review & Remediation — P03 (`hash-robinhood-vs-cuckoo-vs-swiss-bench--g7h5--p03`)

- **Reviewer Scope**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Review Status**: Completed in Wave 2; all blocking and major findings remediated in V2 and re-verified in V3.

## Key Remediation Highlights (V1 -> V2 -> V3)
Replaced incomparable slot-vs-group probe counts with unified 64B cache-line fetch accounting; fixed data-loss bugs on failed insert in Robin Hood & Cuckoo (transactional rollback); asserted churn inserts; added p99 panel & 10-seed SD.

## Post-Remediation Verification
- **Automated Tests**: PASS (`tests_passed: true`)
- **Visual Verification**: `verified_via_view_file`
- **Verified Metrics**: M=4096, 10 seeds, alpha=0.94: Robin-Hood miss mean 1.99 lines (p99=5.0), Cuckoo-4Way 2.00 (p99=2.0), SwissTable-Sim 9.44 (p99=43.6), Linear-Probing 15.63 (p99=81.2). Post-churn (alpha=0.75): Robin-Hood 1.23 vs Linear-Probing 7.62.
