# Differential Privacy Mechanism Utility–Privacy Tradeoff Lab (`differential-privacy-budget-lab--gem5d7b--p12`)

- **Batch**: `20261230-gem-5d7b` | **Slot**: `P12` | **Category**: `E`
- **Entrypoint**: `dp_lab.py` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `3`

## Summary
12-seed exploratory study of Laplace Basic vs Gaussian Basic vs Gaussian zCDP composition (k=20, delta=1e-5) and heavy-tailed Pareto(2.5) clipping bias vs DP noise.

## Exploratory R&D Official Verdict (3 Independent Reviewers)
- **Official Verdict**: `不成立`
- **Chart**: `benchmark_plot.png` (visually verified)
- **Raw Data**: `results.json`

## Independent Review & V3 Iteration
2-to-1 Majority Reviewer Verdict (A: 不成立, B: 部分成立, C: 不成立): 不成立. Strictly honoring pre-registered failure criteria: H1 FAILS — zCDP cuts RMSE by 21.77% (0.010722 vs 0.013705), matching exact theoretical ceiling 20.97% (< 35%). H2 FAILS low-eps clause — C=50/C=6 is 2.15x (< 3x) at eps=0.5 and C=15 (0.021942) actually beats C=6 (0.032892), though high-eps bias dominance C=3/C=15 = 12.07x (>= 2x) passes strongly.

## References
- [Dwork & Roth (2014) The Algorithmic Foundations of Differential Privacy](https://www.cis.upenn.edu/~aaroth/Papers/privacybook.pdf)
- [Bun & Steinke (2016) Concentrated Differential Privacy: Simplifications, Extensions, and Lower Bounds](https://arxiv.org/abs/1605.02065)
- [Amin et al. (2019) Bounding User Contributions: A Bias-Variance Trade-off in Differential Privacy](https://arxiv.org/abs/1905.13302)
