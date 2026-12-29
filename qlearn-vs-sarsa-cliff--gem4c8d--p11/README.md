# Cliff Walking TD Control Lab (Q-Learning vs SARSA vs Expected SARSA) (`qlearn-vs-sarsa-cliff--gem4c8d--p11`)

- **Batch**: `20261230-gem-4c8d` | **Slot**: `P11` | **Category**: `E` | **Status**: `已完成 (V3)`
- **Entrypoint**: `cliff_lab.py` | **Independent Reviews**: `3`
- **Exploratory Official Verdict**: **`有条件成立`**

## Overview

Exploratory R&D study reproducing Sutton & Barto's Cliff Walking TD control benchmark across learning rates alpha in {0.1..0.9} x 10 seeds, contrasting online epsilon-greedy stability against greedy evaluation optimality.

## References

- [Sutton & Barto (2018) Reinforcement Learning: An Introduction, Ch. 6.4-6.6](http://incompleteideas.net/book/the-book-2nd.html)
- [van Seijen et al. (2009) A Theoretical and Empirical Analysis of Expected Sarsa](https://ieeexplore.ieee.org/document/4937653)
- [Watkins & Dayan (1992) Q-Learning](https://link.springer.com/article/10.1007/BF00992698)

## V0–V3 Iteration & Independent Review Log

- **V0**: Initial architecture, claim registration on lab/coordination, and minimal runnable scaffold.
- **V1**: Complete core implementation, interactive UI/CLI, automated unit tests, and exploratory benchmarks.
- **V2**: 3-Reviewer Verdict: 有条件成立. Exact reproduction (10 seeds): online (eps=0.1, 350 eps) ExpectedSARSA dominates for alpha>=0.3 (-21.19 +/- 1.25 at alpha=0.9 vs SARSA -51.45 +/- 16.57, QLearning -48.52 +/- 8.71). Boundary counterexample (Reviewer C): under greedy (eps=0.0) evaluation Q-Learning wins universally (-13.00, 10/10 reach), and at 1500 eps alpha=0.1 SARSA edges ExpectedSARSA online (-21.11 vs -21.84).
- **V3**: Applied all Critical/Major fixes, full regression suite PASS (10/10 Python suites + 7/7 HTML node --check), catalog & compliance verified.

## Benchmark Visualization

![Benchmark](results/cliff_benchmark.png)
