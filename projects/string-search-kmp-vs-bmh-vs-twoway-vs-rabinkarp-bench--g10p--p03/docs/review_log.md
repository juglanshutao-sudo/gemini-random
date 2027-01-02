# Review & Remediation Log — P03 (string-search-kmp-vs-bmh-vs-twoway-vs-rabinkarp-bench--g10p--p03)

- **Batch**: `20261230-g10p`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Charts)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `verified_via_view_file`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Fixed asymmetric op counting (excluded KMP LPS prep; counted Rabin-Karp O(n) hash checks) and replaced Two-Way O(m) slice check with O(1) index loop.
- Added Zipf-weighted English prose, true BMH adversarial needle ('b'+'a'*(m-1) in 'a'*n), wall-clock runtime Panel 3, and 200-trial fuzz test.
- Visually verified V2 string_search_benchmark.png via view_file.

## Post-Remediation Verification

N=12,000, m=32: english_weighted BMH 0.070 ops/ch (0.080ms) vs KMP 1.068 (0.521ms), Naive 1.071 (0.625ms), Rabin-Karp 1.000 (1.374ms), Two-Way 0.999 (1.479ms); dna_4char BMH 0.150 (0.150ms) vs KMP 1.250 (0.648ms); bmh_adversarial BMH explodes to 31.917 ops/ch (16.410ms) vs KMP 1.000 (0.466ms) and Two-Way 1.000 (0.541ms) — 30-35x faster.
