# Solovay-Strassen vs Miller-Rabin / Fermat / Trial97+Fermat 素性检测 12 种子探索实验

- **项目编号**: `solovay-strassen-vs-miller-rabin-fermat-prime-lab--gem68q2--p12`（批次 `20261231-gem-68q2` · 槽位 `P12`）
- **类别**: D · 探索研发与多基线算法实证实验室
- **入口文件**: `experiment.py`
- **探索研发**: 是（官方结论：**有条件成立**）
- **真实需求证据**: 否
- **独立评审人数**: 3 名（真实独立子智能体代码与数据核验）

## 项目简介

在 12 组独立随机种子（100..111，k=3 轮随机底数，含 40 个卡迈克尔数与 160 个混合合数）上对比 Solovay-Strassen、Miller-Rabin、Fermat 与 Trial97+Fermat。Solovay-Strassen 显著击败 Fermat（FPR 0.00125 vs 0.07875，t=-30.1013），与 Miller-Rabin 误报率无显著差异（t=1.9149），但雅可比符号计算导致耗时达 Miller-Rabin 的 1.922x（>1.20x 阈值）。另注：40 个小卡迈克尔数均含 <=97 素因子，故 Trial97+Fermat 在本小范围呈 0 误报但不代表大合数安全性。官方结论：有条件成立。

## 实证图表

![Benchmark Plot](benchmark_plot.png)

完整 12 种子原始数据与配对 t 检验（`df=11, t_crit=2.201`）见同目录 `results.json`，复现命令：`python3 experiment.py`。

## V0–V3 迭代与评审记录

- **V0**: 完成历史 1,072 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**: 完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**: 三名独立评审员（A/B/C）评 PASS_WITH_FIXES / PASS：核验 12 种子统计与图表均清晰无误，指出素性函数缺少 n<2、n∈{2,3} 与偶数输入守卫，且建议在文档说明 40 个小卡迈克尔数均有 <=97 素因子导致 Trial97+Fermat FPR=0 的范围前提。
- **V3**: 为 fermat_test、trial_fermat_test（补充素因子 2）、solovay_strassen 与 miller_rabin 全部补齐 n<2/2,3/偶数定义域守卫，并在 README 与元数据明示 Trial97+Fermat 小因子局限；复跑 12 种子实验确认官方结论（有条件成立）稳健复现。

## 权威参考资料

- [Solovay, R. & Strassen, V. (1977) — A Fast Monte-Carlo Test for Primality, SIAM J. Comput. 6(1), 84–85](https://doi.org/10.1137/0206006)
- [Rabin, M. O. (1980) — Probabilistic Algorithm for Testing Primality, Journal of Number Theory 12(1), 128–138](https://doi.org/10.1016/0022-314X(80)90084-0)
- [OEIS A002997 — Carmichael Numbers](https://oeis.org/A002997)
