# Structured vs Unstructured Magnitude Pruning Lab (NumPy MLP) (`P11`)

- **Batch**: `20261230-gem-8a3c`
- **Category**: `E`
- **Entrypoint**: `pruning_lab.py`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 3

## Overview
Exploratory R&D study comparing Iterative Magnitude Pruning (IMP), One-Shot Magnitude Pruning, Random Pruning, and Structured Neuron Pruning across 0%–90% sparsity on 3-class nonlinear spirals (10 seeds).

## Exploratory R&D Verdict
- **Official Verdict**: `部分成立`
- **3-Reviewer Audit Summary**: 3-Reviewer Unanimous Verdict: 部分成立. Dense acc = 93.67%. H1 partial: IMP@80% beats OneShot_FT (+16.58pp, >=5pp) and Random_FT (+35.92pp, >=15pp), but retains only 93.95% of dense acc (misses >=95%) and benefited from 2x fine-tuning epochs (240 vs 120; at matched 120ep IMP=81.17% still beats OS 71.42% by +9.75pp). H2 fails: at 50% sparsity Structured_FT (93.33%) trails OneShot_FT (93.67%) by only 0.34pp (<3pp), and at 80% Structured_FT (85.42%) beats OneShot_FT (71.42%).
- **Reproducible Artifacts**: `results/summary.json` and `results/*_benchmark.png`

## V2 → V3 Independent Review & Hardening
3-Reviewer Unanimous Verdict: 部分成立. Dense acc = 93.67%. H1 partial: IMP@80% beats OneShot_FT (+16.58pp, >=5pp) and Random_FT (+35.92pp, >=15pp), but retains only 93.95% of dense acc (misses >=95%) and benefited from 2x fine-tuning epochs (240 vs 120; at matched 120ep IMP=81.17% still beats OS 71.42% by +9.75pp). H2 fails: at 50% sparsity Structured_FT (93.33%) trails OneShot_FT (93.67%) by only 0.34pp (<3pp), and at 80% Structured_FT (85.42%) beats OneShot_FT (71.42%).

## References
- [Frankle & Carbin (2019) The Lottery Ticket Hypothesis: Finding Sparse, Trainable Neural Networks](https://arxiv.org/abs/1803.03635)
- [Han et al. (2015) Learning both Weights and Connections for Efficient Neural Networks](https://arxiv.org/abs/1506.02626)
- [Li et al. (2017) Pruning Filters for Efficient ConvNets (Structured Pruning)](https://arxiv.org/abs/1608.08710)
