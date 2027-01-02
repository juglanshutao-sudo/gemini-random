# Crochemore-Perrin Two-Way (O(1) 空间) vs KMP / BMH / 朴素匹配 12 种子 2n 上界探索实验

- **项目编号**：`two-way-crochemore-perrin-vs-kmp-bmh-naive-lab--gem112j9--p15`
- **所属批次**：`20270102-gem-112j9`（槽位 `P15`）
- **分类**：`D` — 探索研发与对照实验
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：`3`

## 项目简介

12 种子对照实验（n=16,000, m=24, median-of-5 计时, df=11, t_crit=2.201）：在真周期模式 (ab)^12（critical_factorization: ell=0, per=2, periodic=True）最坏周期负载上，strict O(1) 空间 Two-Way 实际触发 memory 分支，最大比较次数 16251 严格满足 <= 2n=32000 理论上界，均值 16232 显著优于 KMP（20213.33）、BMH（137563）与朴素匹配（145538.42）；而在随机 ASCII（|Σ|=26）上 BMH 凭借坏字符跳跃仅需 1039.17 次比较显著快于 Two-Way（15345.83）。官方结论：有条件成立。

## 探索研发结论

- **官方结论**：`有条件成立`
- **实验产物**：`experiment.py`、`results.json`、`benchmark_plot.png`（12 种子可复现、预热+5 次中位数计时、配对 t 检验 `df=11, t_crit=2.201`）

## 迭代记录（V0–V3）

- **V0**：完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**：3 名独立评审（A/B/C 均给 PASS_WITH_FIXES）：C 通过 1,200+ 模糊测试验证算法正确性；核心发现原 periodic_worst 模式 b·a^23 的临界分解 periodic=False，未覆盖 Two-Way 最关键的 periodic=True + memory 分支，且周期判别使用了 O(m) 切片。
- **V3**：改用显式 O(1) 空间循环判别周期性（含 ell+1+per<=m 守卫）、将 periodic_worst 模式升级为真周期 (ab)^12（实证触发 periodic=True, ell=0, per=2）、补充 KMP-vs-Two-Way 配对 t 检验、预热+5 次中位数计时与安全对数误差棒；复跑验证 max=16,251 <= 32,000，结论维持「有条件成立」。

## 权威参照（≥3）

- [Crochemore, M. & Perrin, D. (1991) — Two-Way String-Matching (Journal of the ACM 38(3))](https://doi.org/10.1145/116825.116845)
- [GNU C Library (glibc) — str-two-way.h Production Implementation](https://sourceware.org/git/?p=glibc.git;a=blob;f=string/str-two-way.h)
- [Knuth, D. E., Morris, J. H. & Pratt, V. R. (1977) — Fast Pattern Matching in Strings (SIAM J. Comput.)](https://doi.org/10.1137/0206024)
