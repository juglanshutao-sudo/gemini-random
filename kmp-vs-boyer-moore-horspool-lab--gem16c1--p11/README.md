# 探索研发：单模式字符串匹配 BMH vs KMP vs Rabin-Karp vs Naive 基准实验室 (`kmp-vs-boyer-moore-horspool-lab--gem16c1--p11`)

- **批次**：`20261230-gem-16c1` · **槽位**：`P11` · **类别**：`E（探索性算法与基准研究）`
- **当前阶段**：`V3（已完成）` · **独立评审数**：`3`
- **入口文件**：`string_match_lab.py`

## 简介

12 种子可复现实验对比 Boyer-Moore-Horspool、KMP、Rabin-Karp 与 Naive 在随机字符集（Σ=26/Σ=4）及周期性对抗模式下的字符比较/哈希操作数。

## 探索实验结论（官方标签：部分成立）

![Benchmark Plot](benchmark_plot.png)

```json
{
  "h1_bmh_cut_vs_kmp_pct": 91.35,
  "h1_bmh_cut_vs_naive_pct": 91.39,
  "h2_kmp_periodic_ops_per_char": 2.0024,
  "h2_bmh_periodic_ops_per_char": 1.0,
  "h2_kmp_speedup_vs_bmh_periodic_x": 0.5,
  "diag_bmh_worst_bmh_ops_per_char": 31.915,
  "diag_bmh_worst_kmp_ops_per_char": 1.0026
}
```

## V0—V3 迭代与独立评审记录

- **V2 独立评审发现**：3 名独立评审一致指出预注册 H2（T='a'*12k+'b', P='a'*31+'b'）实为 Naive 最坏用例而非 BMH 最坏用例：因 BMH 从右向左匹配，末位 'b'!='a' 仅需 1.0 ops/char 即失配，导致预注册 H2 被实测否证（CRITICAL/MAJOR）。
- **V3 修复与复验**：严格保留原预注册 H2 结果绝不移动靶心（诚实定性为“部分成立”），并新增诊断对照 diag_bmh_worst（P='b'+'a'*31）实证 BMH 右向左最坏退化至 31.915 ops/char（KMP 仅 1.0026）。

## 权威参照

- [Knuth, Morris & Pratt (1977) — Fast Pattern Matching in Strings (SIAM J. Comput.)](https://epubs.siam.org/doi/10.1137/0206024)
- [R. Nigel Horspool (1980) — Practical Fast Searching in Strings (Software: Practice and Experience)](https://onlinelibrary.wiley.com/doi/10.1002/spe.4380100608)
- [Karp & Rabin (1987) — Efficient Randomized Pattern-Matching Algorithms (IBM J. Res. Dev.)](https://ieeexplore.ieee.org/document/5390135)
