# Rate Limiter Benchmark & Core Implementations (`P16`)

- **Batch**: `20261230-gem-6e1f`
- **Category**: `G`
- **Entrypoint**: `rate_limiters.py`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 1

## Overview
From-scratch Token Bucket, Leaky Bucket, Fixed Window Counter, and Sliding Window Log rate limiters with deterministic clock injection, boundary-spike testing, positive-cost validation, and monotonic timestamp guards.

## V2 → V3 Independent Review & Hardening
Reviewer C caught critical out-of-order timestamp counter wipe in FixedWindowLimiter, negative cost inflating TokenBucket/LeakyBucket capacity, and missing monotonic guard in SlidingWindowLogLimiter; all fixed in V3 with regression tests (3/3 tests PASS).

## References
- [RFC 2697 / Token Bucket & Traffic Policing Fundamentals](https://datatracker.ietf.org/doc/html/rfc2697)
- [Stripe Engineering — Scaling Your API with Rate Limiters](https://stripe.com/blog/rate-limiters)
- [Cloudflare — How We Built Rate Limiting Capable of Scaling to Millions of Domains](https://blog.cloudflare.com/counting-things-a-lot-of-different-things/)
