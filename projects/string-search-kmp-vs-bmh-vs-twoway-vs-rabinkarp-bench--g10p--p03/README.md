# Exact String Search Benchmark: Naive vs KMP vs BMH vs Two-Way vs Rabin-Karp

- **批次 / 槽位**: `20261230-g10p` / `P03`
- **类别 / 标签**: `G` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness + Math/Code + Stats/Charts)
- **视觉复验**: `verified_via_view_file`

## 项目简介

Symmetric search-operation and wall-clock runtime benchmark comparing Naive, KMP, Boyer-Moore-Horspool (BMH), Crochemore-Perrin Two-Way, and Rabin-Karp across Zipf-weighted English prose, 4-char DNA, and BMH adversarial inputs.

## 核心机制

Symmetric search-only operation accounting (excluding KMP LPS preprocessing; counting Rabin-Karp O(n) hash window checks), true O(1) index loop in Two-Way (no O(m) slice checks), Zipf-weighted English corpus, true BMH blowup workload ('b'+'a'*(m-1) in 'a'*n), and 200-trial randomized fuzz testing.

## V2–V3 实测结果与验收结论

N=12,000, m=32: english_weighted BMH 0.070 ops/ch (0.080ms) vs KMP 1.068 (0.521ms), Naive 1.071 (0.625ms), Rabin-Karp 1.000 (1.374ms), Two-Way 0.999 (1.479ms); dna_4char BMH 0.150 (0.150ms) vs KMP 1.250 (0.648ms); bmh_adversarial BMH explodes to 31.917 ops/ch (16.410ms) vs KMP 1.000 (0.466ms) and Two-Way 1.000 (0.541ms) — 30-35x faster.

## V2 独立对抗评审整改摘要

- Fixed asymmetric op counting (excluded KMP LPS prep; counted Rabin-Karp O(n) hash checks) and replaced Two-Way O(m) slice check with O(1) index loop.
- Added Zipf-weighted English prose, true BMH adversarial needle ('b'+'a'*(m-1) in 'a'*n), wall-clock runtime Panel 3, and 200-trial fuzz test.
- Visually verified V2 string_search_benchmark.png via view_file.

## 参考项目与文献

- https://www.semanticscholar.org/paper/Two-way-string-matching-Crochemore-Perrin/9f1d98a05e1d223b7f3e4b486cf6f0b27a80eb04
- https://www.semanticscholar.org/paper/Practical-fast-searching-in-strings-Horspool/d9863889cbb044af4dc2d6975f90e371faf8be7a
- https://github.com/BurntSushi/memchr
- https://codebrowser.dev/glibc/glibc/string/str-two-way.h.html
- https://git.musl-libc.org/cgit/musl/tree/src/string/memmem.c
