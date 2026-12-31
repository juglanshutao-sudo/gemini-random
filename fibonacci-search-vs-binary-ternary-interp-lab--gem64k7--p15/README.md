# Fibonacci 无除法搜索 vs 二分 / 三分 / 插值搜索 12 种子多分布探索实验

- **项目编号**：`fibonacci-search-vs-binary-ternary-interp-lab--gem64k7--p15`
- **所属批次**：`20261231-gem-64k7`（槽位 `P15`）
- **分类**：D · 探索研发与多基线算法实证实验室
- **状态**：已完成（V3）
- **入口文件**：`experiment.py`

## 项目概述

在有序数组 N=32,768、精确 50% 命中/50% 未命中 2,000 次查询与 12 种子下，对比 Fibonacci、Binary、Ternary 与 Interpolation 搜索在均匀、指数偏斜与 16 聚簇分布上的平均比较次数。实测 Fibonacci（15.60 / 14.74 / 15.42）在全部 3 种分布上均以 0 次除法显著优于三分搜索（18.54 / 17.33 / 18.31），并在指数偏斜与聚簇分布上大幅胜过退化的插值搜索（4383.1 与 511.4 次）；但相比二分搜索（14.49 / 13.51 / 14.30）仍有 7.6%–9.1% 比较开销（超过 5% 阈值），且在均匀分布上插值搜索仍以 3.77 次遥遥领先。官方结论：部分成立。

## 官方实验结论

- **结论标签**：`部分成立`
- **独立评审人数**：3 名（A/B/C 全覆盖）

## V0—V3 迭代与独立评审记录

- **V0**：完成历史 1,008 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**：3 名独立评审员（A/B/C）全覆盖审核：评审员 C 评 PASS（图表清晰、对数纵轴合理）；评审员 A/B 评 PASS_WITH_FIXES，指出 clustered 分布中 arr[i]+1 常仍在数组中导致实际命中率升至 ~67% 而非 50%，并建议在 idx==-1 时显式断言 q not in arr_set。
- **V3**：已修正 miss 查询生成器保证全部未命中键严格不在 arr_set 中，并补充 assert q not in arr_set 双向校验；重跑 12 种子后 Fibonacci 相对 Binary 的真实比较差距为 7.6%–9.1%（超 5% 阈值），官方结论据实自动降级为“部分成立”，视觉复检 benchmark_plot.png 通过。

## 参考资料

- [Kiefer, J. (1953) — Sequential Minimax Search for a Maximum, Proceedings of the AMS 4(3):502–506](https://doi.org/10.1090/S0002-9939-1953-0055639-3)
- [Knuth, D. E. (1998) — The Art of Computer Programming, Vol. 3: Sorting and Searching (Section 6.2.1)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [Perl, Y., Itai, A., & Avni, H. (1978) — Interpolation Search — A Log Log N Search, Communications of the ACM 21(7):550–553](https://doi.org/10.1145/359545.359557)
