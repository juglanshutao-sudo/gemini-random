# Bloom Filter Hash Independence vs Kirsch-Mitzenmacher & Correlation Lab (`P12`)

- **Project ID**: `bloom-filter-hash-corr-lab--gem10a8--p12`
- **Batch**: `20261230-gem-10a8` | **Category**: `E` | **Status**: `已完成 (V3)`
- **Entrypoint**: `hash_bloom_lab.py`
- **Independent Reviews**: `3`
- **Official Scientific Verdict**: `有条件成立`

## Overview
12-seed, 50,000-probe/seed exploratory R&D lab comparing Independent k=7 BLAKE2b hashing, Kirsch-Mitzenmacher double hashing, and linearly correlated hashing against theoretical FPR.

## V2 Independent Review -> V3 Fixes
Increased probes 5x to 50k/seed and added wall-clock timing (KM achieves 2.80x speedup, 71.4% fewer hash ops, <=1.79% diff at n in {1600,2400}; linear inflates FPR 29.46x). Fixed clipped plot title and honestly scoped verdict to 有条件成立 because ultra-low FPR at n=1000 (0.059% vs 0.067%) yields 13.56% relative diff despite only 0.008 pp absolute diff.

## Authoritative References
- [Bloom (1970) Space/Time Trade-offs in Hash Coding with Allowable Errors, CACM](https://doi.org/10.1145/362686.362692)
- [Kirsch & Mitzenmacher (2008) Less Hashing, Same Performance: Building a Better Bloom Filter](https://doi.org/10.1002/rsa.20208)
- [Broder & Mitzenmacher (2004) Network Applications of Bloom Filters: A Survey](https://doi.org/10.1080/15427951.2004.10129096)
