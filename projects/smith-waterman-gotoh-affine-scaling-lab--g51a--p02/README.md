# Smith-Waterman & Gotoh Affine-Gap Local Alignment Scaling Lab

> Batch `20270102-g51a` · Slot `P02` · Category `F` · Status `V3`

Pure-Python bioinformatics local alignment lab contrasting exact Gotoh affine-gap DP, linear-gap Smith-Waterman, banded Gotoh (w=16), and X-Drop Gotoh (X=18) across 90% homologs, 22bp indel bursts, and divergent random DNA.

## Key Findings & Verification
- **Outcome**: At N=360 on 22bp indel bursts, exact Gotoh takes 47.93 ms; Gotoh Banded (w=16) runs 6.8x faster (7.06 ms) but loses 57% sensitivity (0.4295 affine ratio), whereas Gotoh X-Drop (X=18) runs 5.9x faster (8.06 ms) while retaining 0.9719 affine optimality.
- **Automated Verification**: `2/2 unittest`
- **Adversarial Review & V2 Remediation**: Audited by 3 independent adversarial reviewers (R1 Algorithm, R2 Benchmark, R3 Visualization). V2 excluded linear-gap SW from affine ratio division, fixed homolog_90 length truncation, added strict gap-penalty/bool validation, and annotated triple-overlap 1.00 curves; 2/2 unit tests pass.

## Benchmark Visualization
![V2 Benchmark Chart](assets/benchmark.png)

## Reference Projects & Gap Analysis
- **[Parasail SIMD Pairwise Alignment](https://github.com/jeffdaily/parasail)**: Parasail targets C/SIMD throughput; our lab isolates algorithmic speed/sensitivity trade-offs between banding and X-drop pruning under affine indel bursts.
- **[SSW Library (Striped Smith-Waterman)](https://github.com/mengyao/Complete-Striped-Smith-Waterman-Library)**: SSW implements exact striped SW; our lab directly quantifies where fixed-width banding collapses (0.43x score) on 22bp indels while X-drop retains 0.97x.
- **[Biopython Bio.Align.PairwiseAligner](https://biopython.org/docs/latest/api/Bio.Align.html)**: Biopython abstracts alignment behind C extensions; our lab exposes transparent Gotoh M/I/D recurrence tables with controlled affine ratio benchmarking.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
