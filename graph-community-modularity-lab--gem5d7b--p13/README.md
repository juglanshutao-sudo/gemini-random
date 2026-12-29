# Graph Community Detection & Modularity Resolution Limit Lab (`graph-community-modularity-lab--gem5d7b--p13`)

- **Batch**: `20261230-gem-5d7b` | **Slot**: `P13` | **Category**: `E`
- **Entrypoint**: `community_lab.py` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `3`

## Summary
10-seed exploratory study comparing Label Propagation, Louvain Modularity, and Spectral Clustering on 4-community SBMs plus Fortunato–Barthélemy resolution limit on Ring of 24 K4 cliques.

## Exploratory R&D Official Verdict (3 Independent Reviewers)
- **Official Verdict**: `成立`
- **Chart**: `benchmark_plot.png` (visually verified)
- **Raw Data**: `results.json`

## Independent Review & V3 Iteration
Unanimous 3/3 Reviewer Verdict: 成立. H1 PASSES: at mu=0.35, Louvain (0.9142, +0.5025) and Spectral (0.8990, +0.4873) decisively beat LPA (0.4117). H2 PASSES: on Ring of 24 K4 cliques, gamma=1.0 merges to 13.5 communities (NMI=0.8945 < 0.90), while gamma=2.0/3.5/5.0 recovers all 24.0 cliques (NMI=1.0000), matching exact theory gamma*=12/7=1.714.

## References
- [Fortunato & Barthélemy (2007) Resolution Limit in Community Detection, PNAS 104:36](https://www.pnas.org/doi/10.1073/pnas.0605965104)
- [Blondel et al. (2008) Fast Unfolding of Communities in Large Networks (Louvain)](https://arxiv.org/abs/0803.0476)
- [Raghavan, Albert & Kumara (2007) Near Linear Time Algorithm to Detect Community Structures (LPA)](https://arxiv.org/abs/0709.2938)
