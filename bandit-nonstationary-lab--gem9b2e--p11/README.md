# Bandit Non-Stationary Lab (`P11` · Batch `20261230-gem-9b2e`)

- **Category**: `E` | **Status**: `已完成 (V3)` | **Independent Reviews**: `3`
- **Entrypoint**: `bandit_lab.py`
- **Exploratory R&D Official Verdict**: `边界化否证`

## Overview
Exploratory R&D study comparing stationary (UCB1, Thompson Sampling) vs. forgetting (Discounted-UCB, Sliding-Window TS, Discounted TS) bandits across stationary, abrupt-switch, and sinusoidal-drift regimes with paired bootstrap 95% CIs.

## V2 Independent Review & Fixes
3-Reviewer Verdict: 边界化否证 (Unanimous A & C). DiscountedTS cuts TS regret by 46.26% on abrupt switch & 39.25% on drift, but global forgetting incurs 386.13% stationary tax (346% even at K=4) and only beats UCB1 under high-frequency switches (+22.52% at 200-step switches).

## References
- [Garivier & Moulines (2011) On Upper-Confidence Bound Policies for Switching Bandit Problems](https://arxiv.org/abs/0805.3415)
- [Raj & Kalyani (2017) Taming Non-Stationary Bandits: A Bayesian Approach (Discounted TS)](https://arxiv.org/abs/1707.09727)
- [Auer, Cesa-Bianchi & Fischer (2002) Finite-time Analysis of the Multiarmed Bandit Problem](https://link.springer.com/article/10.1023/A:1013689704352)
