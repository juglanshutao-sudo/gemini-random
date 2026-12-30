# Hash Table Tail Latency: Linear Probing vs Robin Hood vs 2-Table Cuckoo Lab

- **Project ID**: `cuckoo-vs-robinhood-hash-lab--gem11d4--p13`
- **Batch**: `20261230-gem-11d4` (`P13`, Category `E`)
- **Entrypoint**: `hashtable_probe_lab.py`
- **Independent Reviews**: 3

## Overview
12-seed exploratory R&D lab (M=4096) comparing Linear Probing, Robin Hood, and 2-Table Cuckoo hashing: at alpha=0.85 Robin Hood keeps identical hit mean (3.97) while cutting hit P99 by 68.41% and miss mean by 81.5% (H1 confirmed); Cuckoo at alpha=0.45 hits P99=2.0 (0% fail), while alpha=0.55 finite-size fail rate is 66.7% (<90% preregistered threshold).

## Exploratory R&D Verdict
- **Official Verdict**: `部分成立`
- **Artifacts**: `results.json` (12-seed metrics), `benchmark_plot.png` (visually inspected)

## V0–V3 Iteration Log
- **V0**: Verified 0% overlap against 160 historical projects; registered claim on lab/coordination and branched batch/20261230-gem-11d4 from main.
- **V1**: Built runnable hashtable_probe_lab.py prototype, passed initial syntax/unit tests and 12-seed benchmark + PNG visual check.
- **V2**: Completed 3 independent read-only subagent review(s) auditing logic, security/edge cases, and statistical fairness.
- **V3**: Added unsuccessful-lookup probe measurement exercising Robin Hood early-exit (cur_d > psl[idx]), showing 81.5% miss-mean reduction at alpha=0.85 while preserving honest 部分成立 verdict on H2 finite-size transition (66.7% vs 90%).

## Authoritative References
- [Celis, Larson & Munro (1985) Robin Hood Hashing, FOCS](https://doi.org/10.1109/SFCS.1985.48)
- [Pagh & Rodler (2004) Cuckoo Hashing, Journal of Algorithms](https://doi.org/10.1016/j.jalgor.2003.12.002)
- [Knuth (1998) The Art of Computer Programming Vol. 3: Sorting and Searching (Section 6.4)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
