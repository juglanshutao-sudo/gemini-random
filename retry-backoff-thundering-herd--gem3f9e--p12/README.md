# Retry Backoff & Jitter Thundering Herd Recovery Lab (`retry-backoff-thundering-herd--gem3f9e--p12`)

- **Batch**: `20261230-gem-3f9e` · **Slot**: `P12` · **Category**: `E`
- **Entrypoint**: `retry_lab.py` · **Independent Reviews**: `3`
- **Official Scientific Verdict**: `成立`

## Overview
12-seed discrete-time distributed outage recovery benchmark (500 clients, cap=40 req/tick, max_ticks=1200) comparing Fixed, Exponential NoJitter, Equal Jitter, Full Jitter, and Decorrelated Jitter.

## Independent Audit & V3 Iteration
3/3 Independent Reviewers (A, B, C) caught MAJOR right-censoring of Exp_NoJitter at max_ticks=220 (40% completion); V3 extended max_ticks=1200 so all 5 strategies reach 100% completion (Exp_NoJitter t95=638.0, attempts=4880.0). Uncensored verdict 成立: Full Jitter cuts peak load 81.70% (91.5 vs 500), speeds up t95 by 95.23% vs NoJitter & 45.66% vs Fixed, and cuts attempts 49.35%; Decorrelated Jitter is strongest overall (peak 70.08, attempts 1860.2, t95 29.01).

## References
- [Brooker, M. (2015) Exponential Backoff and Jitter, AWS Architecture Blog](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/)
- [Google SRE Book: Handling Overload & Client-Side Throttling](https://sre.google/sre-book/handling-overload/)
- [RFC 9110 / HTTP Retry-After & Distributed Backoff Best Practices](https://datatracker.ietf.org/doc/html/rfc9110)
