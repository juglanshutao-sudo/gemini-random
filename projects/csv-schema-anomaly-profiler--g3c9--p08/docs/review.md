# Independent Adversarial Review — P08 (`csv-schema-anomaly-profiler--g3c9--p08`)

- **Reviewers**: 1 independent reviewer (Real-Demand CLI Adversarial Audit)
- **Audit Scope**: Implementation correctness, baseline fairness, edge-case counterexamples, and regression coverage.

## Key Findings (Wave 2 Audit)
1. Empty, BOM-only, or whitespace-only CSV inputs triggered an unhandled `IndexError`.
2. Numeric sentinel values (`-999`, `-9999`, `99999`) distorted IQR/MAD bounds and masked real outliers.
3. Naive index-based quartile slicing diverged from standard inclusive quartiles on small columns.

## V2 Remediation Applied
- Guarded empty, BOM-only, and whitespace-only inputs cleanly without `IndexError`.
- Filtered numeric sentinels (`-999`, `-9999`, `99999`) before IQR/MAD outlier computation.
- Switched to `statistics.quantiles(..., n=4, method='inclusive')`.

## Post-Fix Verification
- Automated test suite (`python3 -m unittest discover -s tests -v`): **PASS**
- Visual check status: `not_applicable_cli`
