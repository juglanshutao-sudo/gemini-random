# Lossless Compression Lab: LZ77+Huff vs BWT+MTF+RLE0+Huff vs Adaptive Arithmetic

- **Batch / Slot**: `20261230-g4d2` / `P03`
- **Category**: `G` (Exploration R&D)
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/run_benchmark.py`
- **Independent Review**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Visual Verification**: `verified_via_view_file`

## Overview

Controlled lossless compression lab comparing LZ77+Huffman, BWT+MTF+RLE0+Huffman, and Adaptive Arithmetic coding on exact 3,200-byte English prose, JSON logs, DNA motifs, and incompressible random noise.

## Core Mechanism

Full RLE0 zero-run coding stage between MTF and Huffman, 1-byte stored-block fallback header capping incompressible expansion at <=8.002 bpb, strict LZ77 window/match validation, and 3-repeat median throughput.

## Verified V2 Benchmark Results

| Corpus (3,200 B) | Order-0 H0 (bpb) | LZ77+Huff (bpb / KiB/s) | BWT+MTF+RLE0+Huff (bpb / KiB/s) | AdaptiveArith (bpb / KiB/s) |
| :--- | ---: | ---: | ---: | ---: |
| English Prose | 4.303 | 1.380 / **5,273.1** | **1.202** / 475.1 | 4.688 / 418.5 |
| JSON Logs | 4.238 | 1.565 / **2,854.5** | **1.137** / 520.1 | 4.622 / 297.9 |
| DNA Motifs | 1.999 | 3.640 / 95.7 | **1.538** / 443.1 | 2.417 / **606.2** |
| Random Noise | 7.943 | **8.002** / **692.5** | **8.002** / 311.4 | **8.002** / 329.0 |

**Key Finding:** Adding RLE0 lets `BWT+MTF+RLE0+Huff` achieve the lowest bits/byte on all structured corpora—including 1.538 bpb on DNA motifs (beating order-0 entropy H0=1.999 bpb)—while `LZ77+Huff` encodes prose 11x faster (5,273.1 vs 475.1 KiB/s) and stored-block fallback bounds incompressible noise to 8.002 bpb.

## V2 Adversarial Review Fixes

- Validated LZ77 bounds (`1 <= window <= 65535`, `3 <= max_match <= 255`, `1 <= dist <= len(out)`) to eliminate silent corruption on malformed streams.
- Added a 1-byte stored-block fallback header across all 3 pipelines, capping random-noise expansion at 3,201 bytes (8.002 bpb).
- Implemented a genuine RLE0 (RUNA/RUNB-style) zero-run stage inside `BWT+MTF+RLE0+Huff`.
- Normalized all 4 corpora to exact 3,200 bytes with 3-repeat median KiB/s throughput and added adaptive-model rescaling (`>16384`) + edge-case round-trip tests.

## How to Run & Verify

```bash
python3 src/run_benchmark.py && python3 -m unittest discover -s tests -v
```

## Verified References

- https://www.cs.jhu.edu/~langmea/resources/burrows_wheeler.pdf
- https://web.stanford.edu/class/ee398a/handouts/papers/WittenACM87ArithmCoding.pdf
- https://github.com/madler/zlib
- https://sourceware.org/bzip2/
