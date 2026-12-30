# Streaming Heavy-Hitter Sketches Benchmark (Count-Min / CountSketch / Misra-Gries / Space-Saving)

- **Batch / Slot**: `20261231-g27m` / `P04`
- **Domain**: `G` | **Exploration R&D**: `True` | **Real-Demand Utility**: `False`
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/benchmark.py`

## 1. Overview & Core Mechanism
Memory-matched streaming heavy-hitter benchmark comparing Count-Min, CountSketch, Misra-Gries, and heap-backed Space-Saving across Zipf skew alpha in {0.8, 1.1, 1.4, 1.7}.

**Core Mechanism**: Equalized ~510-slot memory budget (5x102 CM/CS with universal multiply-shift hashing + bounded Top-20 tracker, MG 256, lazy min-heap Space-Saving 170) across 5 seeds and 20,000 events.

## 2. Verified Reference Projects & Gap Analysis
- https://github.com/apache/datasketches-cpp
- https://github.com/apache/datasketches-python
- https://github.com/cafaro/CMSS

**Gap Analysis**: Apache DataSketches focuses on production C++/Python Frequent Items without side-by-side equal-slot comparisons against raw Count-Min, CountSketch, and Misra-Gries across Zipf regimes; this lab enforces strict sublinear memory without oracle key leakage.

## 3. Key Verification Results & Findings
- **Top-20 相对误差 (5 seeds, 20k events, ~510-slot 等内存预算)**: `SpaceSaving(170)` 误差最低（`α=0.8` 时 `0.02508`，`α=1.1` 时 `0.00032`，`α∈{1.4, 1.7}` 达 **`0.0` 精确值**）；惰性最小堆使其耗时从 V1 `68.52 ms` 降至 **`5.52–12.67 ms`**。
- **吞吐与低偏斜表现**: `MisraGries(256)` 最快（`2.37–4.56 ms`, `100%` Top-20 召回）；移除 `max(0, ...)` 上偏截断与无界哈希缓存后，`CountSketch(5x102)` (`0.1076 → 0.0256`) 在中低偏斜 (`α ≤ 1.4`) 明显优于 `CountMin(5x102)` (`0.6916 → 0.0232`)。

## 4. Quick Start & Automated Verification
```bash
python3 -m unittest discover -s tests -v
```
