# Lossless Compression Codec Lab vs Shannon Entropy H0 (`compression-codec-lab--gem4c8d--p13`)

- **Batch**: `20261230-gem-4c8d` | **Slot**: `P13` | **Category**: `E` | **Status**: `已完成 (V3)`
- **Entrypoint**: `codec_lab.py` | **Independent Reviews**: `3`
- **Exploratory Official Verdict**: **`已证实`**

## Overview

Exploratory R&D benchmark of from-scratch lossless Huffman, LZ77, LZW, and MTF+Huffman codecs against 0th-order Shannon entropy H0 across 4 corpora and 6 extreme edge-case byte payloads.

## References

- [Shannon (1948) A Mathematical Theory of Communication](https://people.math.harvard.edu/~ctm/home/text/others/shannon/entropy/entropy.pdf)
- [Ziv & Lempel (1977) A Universal Algorithm for Sequential Data Compression](https://ieeexplore.ieee.org/document/1055714)
- [Welch (1984) A Technique for High-Performance Data Compression (LZW)](https://ieeexplore.ieee.org/document/1659158)

## V0–V3 Iteration & Independent Review Log

- **V0**: Initial architecture, claim registration on lab/coordination, and minimal runnable scaffold.
- **V1**: Complete core implementation, interactive UI/CLI, automated unit tests, and exploratory benchmarks.
- **V2**: 3-Reviewer Verdict: 已证实. 100% lossless round-trip verified across all 4 corpora and all 6 edge payloads (empty, 1-byte, 500x repeated, all 256 bytes); LZ77/LZW beat H0 on structured corpora (JSON logs, DNA repeats, English prose) while no codec beats H0 on random binary. Minor note (Reviewers A/B): bit-cost uses estimated header/packed-token formulas rather than full binary framing.
- **V3**: Applied all Critical/Major fixes, full regression suite PASS (10/10 Python suites + 7/7 HTML node --check), catalog & compliance verified.

## Benchmark Visualization

![Benchmark](results/codec_benchmark.png)
