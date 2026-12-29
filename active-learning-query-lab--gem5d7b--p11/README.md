# Active Learning Query Strategies under Label Budget & Class Imbalance (`active-learning-query-lab--gem5d7b--p11`)

- **Batch**: `20261230-gem-5d7b` | **Slot**: `P11` | **Category**: `E`
- **Entrypoint**: `al_lab.py` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `3`

## Summary
10-seed exploratory study comparing Random, Entropy, Margin, QBC, and Core-Set active learning on balanced (50:50) and 10:1 imbalanced nonlinear classification.

## Exploratory R&D Official Verdict (3 Independent Reviewers)
- **Official Verdict**: `部分成立`
- **Chart**: `benchmark_plot.png` (visually verified)
- **Raw Data**: `results.json`

## Independent Review & V3 Iteration
Unanimous 3/3 Reviewer Verdict: 部分成立. H1 FAILS: on 50:50 task, Random/Margin/Entropy/CoreSet all hit 90% acc at 18 labels (0% reduction; QBC needs 36), though Margin reaches 95.60% vs Random 91.50% at N=60. H2 PASSES: on 10:1 imbalance at N=60, Margin/Entropy achieve 0.9360 macro-F1 (+0.1268 vs Random 0.8092), QBC 0.8733 (+0.0641), CoreSet 0.8603 (-0.0757 vs Margin). Binary Entropy === Margin identically (updated plot with dashed overlay).

## References
- [Settles (2009) Active Learning Literature Survey, UW-Madison CS TR 1648](https://burrsettles.com/pub/settles.activelearning.pdf)
- [Sener & Savarese (2018) Active Learning for Convolutional Neural Networks: A Core-Set Approach](https://arxiv.org/abs/1708.00489)
- [Seung, Opper & Sompolinsky (1992) Query by Committee, COLT](https://dl.acm.org/doi/10.1145/130385.130417)
