# P11 — Overfitting Dynamics & Early Stopping Patience under Label Noise Lab

- **Project ID**: `early-stopping-patience-lab--gem9c4f--p11`
- **Batch**: `20261230-gem-9c4f` | **Category**: `E` | **Status**: `已完成 (V3)`
- **Entrypoint**: `earlystop_lab.py` | **Independent Reviews**: `3`
- **Official Verdict**: `成立`

## Overview
12-seed exploratory R&D benchmark comparing Fixed_200, EarlyStop_P3, EarlyStop_P10, and L2_WeightDecay (0.05) on a 2-layer ReLU MLP trained with mini-batch SGD under 0% clean vs 20% noisy labels.

## V0–V3 Iteration Log
- **V0**: Zero-overlap check against 128 historical projects & `lab/coordination` registration.
- **V1**: Core implementation & baseline verification.
- **V2 (Independent Review)**: All 3 Independent Reviewers (A, B, C) flagged that V1 full-batch GD (lr=0.08, 200 steps) was severely under-trained (clean_0pct never triggered early stopping; noisy_20pct EarlyStop_P10 trailed Fixed_200 -> V1 已否证).
- **V3 (Fixes & Regression)**: Upgraded optimizer to mini-batch SGD (batch_size=32, lr=0.12, hidden=64, 200 epochs) and re-ran 12 seeds: on 20% noise, EarlyStop_P10 cuts test BCE loss 51.19% (1.0634->0.5190), gains +4.36 pp accuracy (70.13%->74.49%) in 7.7% epochs (15.4/200); on 0% clean, P3 stops prematurely (-5.72 pp vs Fixed_200); L2 beats P10 by +2.24 pp on noisy data (76.73%). Official Verdict: 成立.

## Authoritative References
- [Prechelt (1998) Early Stopping — But When?, Neural Networks: Tricks of the Trade](https://link.springer.com/chapter/10.1007/3-540-49430-8_3)
- [Zhang et al. (2017) Understanding Deep Learning Requires Rethinking Generalization, ICLR](https://arxiv.org/abs/1611.03530)
- [Li, Soltanolkotabi & Oymak (2020) Gradient Descent with Early Stopping is Provably Robust to Label Noise, AISTATS](https://arxiv.org/abs/1903.11680)

## Benchmark Plot
![Benchmark Plot](benchmark_plot.png)
