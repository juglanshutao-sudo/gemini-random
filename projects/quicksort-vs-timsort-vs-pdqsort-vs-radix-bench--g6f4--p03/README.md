# Sorting Algorithm Lab: Quicksort-3Way vs Timsort vs PDQSort vs LSD-Radix256

- **Batch**: `20261230-g6f4` | **Slot**: `P03` | **Category**: `G`
- **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/run_benchmark.py`
- **Reviewers**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Visual Verification**: `verified_via_view_file`

## Summary
Instrumented sorting benchmark measuring comparisons, writes, and warmed median wall-clock across random, nearly-sorted, reversed, Zipf duplicates, and Musser anti-quicksort adversarial inputs.

## Core Mechanism
PDQSort with ascending/descending monotonic run detection, Tukey ninther pivot (size>128), and pattern-breaking swaps; symmetric write accounting across Timsort and Quicksort-3Way; 5-seed warmed median timing.

## Verified V2/V3 Benchmark & Test Results
n=4000 (5 seeds): reversed PDQSort 3,999 comps (0.354ms) ~= Timsort-Py 4,000 comps (0.361ms) vs Quicksort-3Way 203,256 comps (12.527ms); anti_qsort PDQSort 85,663 comps (11.971ms) vs Quicksort-3Way 128,345 (19.536ms) vs Timsort-Py 40,042 (4.002ms) vs LSD-Radix256 0 comps / 8,000 writes (3.262ms); zipf_duplicates PDQSort 23,573 comps (1.755ms) vs Timsort-Py 56,711 (10.816ms).

## Verified References
- https://webpages.charlotte.edu/rbunescu/courses/ou/cs4040/introsort.pdf
- https://github.com/python/cpython/blob/main/Objects/listsort.txt
- https://github.com/orlp/pdqsort
- https://arxiv.org/abs/2106.05123
