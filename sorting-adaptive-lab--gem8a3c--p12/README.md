# Adaptive Sorting Lab (Natural Merge vs 2-Way/3-Way Quicksort vs Heapsort) (`P12`)

- **Batch**: `20261230-gem-8a3c`
- **Category**: `E`
- **Entrypoint**: `sorting_lab.py`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 3

## Overview
Exploratory R&D benchmark measuring exact key comparisons of Natural Merge Sort, Median-of-3 2-Way Quicksort, 3-Way Dutch National Flag Quicksort, and Heapsort across uniform, 95%-sorted, 10-key duplicate, and reverse-run workloads (N=4,000, 10 seeds).

## Exploratory R&D Verdict
- **Official Verdict**: `部分成立`
- **3-Reviewer Audit Summary**: 3-Reviewer Unanimous Verdict: 部分成立. H1 fails on 5%-random-swap nearly_sorted_95 (NaturalMerge 36,108 vs Quick2Way 66,396 = 1.84x, Heapsort 86,258 = 2.39x, both <3x) because global swaps shatter runs; holds strongly on reverse_runs (5.54x / 6.95x) and Reviewer C's k_sorted disp=1 (15.98x / 21.65x). H2 passes duplicate speedup (2.89x >= 2x on duplicates_10) but misses uniform <=1.15x cap (1.178x with mid pivot; median-of-3 fixes uniform to 1.079x but regresses on nearly_sorted/reverse_runs).
- **Reproducible Artifacts**: `results/summary.json` and `results/*_benchmark.png`

## V2 → V3 Independent Review & Hardening
3-Reviewer Unanimous Verdict: 部分成立. H1 fails on 5%-random-swap nearly_sorted_95 (NaturalMerge 36,108 vs Quick2Way 66,396 = 1.84x, Heapsort 86,258 = 2.39x, both <3x) because global swaps shatter runs; holds strongly on reverse_runs (5.54x / 6.95x) and Reviewer C's k_sorted disp=1 (15.98x / 21.65x). H2 passes duplicate speedup (2.89x >= 2x on duplicates_10) but misses uniform <=1.15x cap (1.178x with mid pivot; median-of-3 fixes uniform to 1.079x but regresses on nearly_sorted/reverse_runs).

## References
- [Tim Peters (2002) TimSort Description (CPython listsort.txt)](https://github.com/python/cpython/blob/main/Objects/listsort.txt)
- [Bentley & McIlroy (1993) Engineering a Sort Function (3-Way Partitioning)](https://onlinelibrary.wiley.com/doi/10.1002/spe.4380231105)
- [Petersson & Moffat (1995) A Framework for Adaptive Sorting](https://www.sciencedirect.com/science/article/pii/S0166218X9400042B)
