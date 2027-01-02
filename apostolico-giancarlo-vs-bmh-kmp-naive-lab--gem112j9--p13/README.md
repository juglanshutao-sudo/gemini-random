# Apostolico-Giancarlo vs BMH / KMP / 朴素匹配 12 种子字符表敏感性探索实验

- **项目编号**：`apostolico-giancarlo-vs-bmh-kmp-naive-lab--gem112j9--p13`
- **所属批次**：`20270102-gem-112j9`（槽位 `P13`）
- **分类**：`D` — 探索研发与对照实验
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：`3`

## 项目简介

12 种子对照实验（n=16,000, m=24, median-of-5 计时, df=11, t_crit=2.201）：在重复 DNA（|Σ|=4）与周期二进制（|Σ|=2）负载上，Apostolico-Giancarlo 搜索期仅需 7390.33 与 8357.67 次字符比较，显著少于 BMH（10313.17 / 96502.75）与 KMP（19745.5 / 17092.67）；但在随机 ASCII（|Σ|=26）上 BMH 墙钟耗时更短（0.14 ms vs AG 0.51 ms, t=43.01）。官方结论：有条件成立。

## 探索研发结论

- **官方结论**：`有条件成立`
- **实验产物**：`experiment.py`、`results.json`、`benchmark_plot.png`（12 种子可复现、预热+5 次中位数计时、配对 t 检验 `df=11, t_crit=2.201`）

## 迭代记录（V0–V3）

- **V0**：完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**：3 名独立评审（A/B/C 均给 PASS_WITH_FIXES）：C 完成 1,200+ 随机/对抗模糊测试全通过并复现比较数 t 检验；指出单次计时噪声掩盖了 ASCII 随机负载上 BMH 相对 AG 的真实耗时优势，且对数坐标误差棒下溢。
- **V3**：升级预热+5 次中位数计时、显式标注搜索期比较口径与 skip 移位开销、对数坐标下误差棒安全钳位、持久化 raw_per_seed；去噪后 ASCII 随机负载 BMH 显著快于 AG（t=43.01），官方结论诚实更新为「有条件成立」。

## 权威参照（≥3）

- [Apostolico, A. & Giancarlo, R. (1986) — The Boyer-Moore-Galil String Searching Strategies Revisited (SIAM J. Comput.)](https://doi.org/10.1137/0215007)
- [Horspool, R. N. (1980) — Practical Fast Searching in Strings (Software: Practice and Experience)](https://doi.org/10.1002/spe.4380100608)
- [Charras, C. & Lecroq, T. (2004) — Handbook of Exact String-Matching Algorithms](https://www-igm.univ-mlv.fr/~lecroq/string/)
