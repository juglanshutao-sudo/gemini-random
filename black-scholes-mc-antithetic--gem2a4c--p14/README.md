# Black-Scholes European Call Analytical vs Antithetic & Control Variate MC Lab

- **Project ID**: `black-scholes-mc-antithetic--gem2a4c--p14`
- **Batch**: `20261230-gem-2a4c` (`P14`, Category `F`)
- **Entrypoint**: `index.html`
- **Status**: `已完成 (V3)` | **Independent Reviews**: `1`

## Summary
Interactive browser simulation + Python numerical verifier comparing closed-form Black-Scholes European Call pricing against Crude Monte Carlo, Antithetic Variates (~1.8-2.1x VRF), and discounted-S_T Control Variate (~7-10x VRF).

## V0–V3 Iteration Log
- **V0**: Zero-overlap verification against 112 historical projects, lab/coordination claim registration, and isolated batch branch creation.
- **V1**: Full core implementation, unit self-tests / numerical verifiers, and multi-seed reproducible benchmarks.
- **V2**: Independent Reviewer C flagged in-sample beta estimation bias in verify_bs.py's control variate calculation.
- **V3**: Updated verify_bs.py to estimate optimal beta on a disjoint 10,000-path pilot sample (VRF: Antithetic 1.82x, Control Variate 6.95x); passed node --check & verify_bs.py PASS.

## Authoritative References
- [Black & Scholes (1973) The Pricing of Options and Corporate Liabilities, Journal of Political Economy](https://www.jstor.org/stable/1831029)
- [Glasserman (2003) Monte Carlo Methods in Financial Engineering, Springer](https://link.springer.com/book/10.1007/978-0-387-21617-1)
- [Boyle (1977) Options: A Monte Carlo Approach, Journal of Financial Economics](https://www.sciencedirect.com/science/article/pii/0304405X77900058)
