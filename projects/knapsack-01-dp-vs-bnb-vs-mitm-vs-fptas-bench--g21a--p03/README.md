# 0-1 背包精确与近似算法基准台 (Exact DP vs Branch-and-Bound vs MITM vs FPTAS)

- **批次 / 槽位**: `20261230-g21a` / `P03`
- **分类**: `G` ｜ **探索研发**: `True` ｜ **真实需求**: `False`
- **入口**: `src/run_benchmark.py` ｜ **阶段**: `V3` ｜ **视觉验收**: `passed_real_png_visual_inspection`

## 简介

在无相关、弱相关、强相关与子集和四类 Pisinger 实例（10–12 种子）下，系统对比精确 DP、Dantzig 上界分支定界、线性双指针归并中途相遇（MITM）与修复版 Ibarra-Kim FPTAS 的扩展耗时及 ε-近似权衡。

## 核心机制

修复 FPTAS 中不可行大重量高价值物品抬高 v_max 导致小价值物品被清零的严重数学 Bug（原返回 0 而非 10），删除使耗时翻倍的冗余首轮 DP，并将 MITM 枚举内排序改为 O(m) 双指针归并。

## V2 基准与测试结果

n=30 无相关（W_max=1000, 10 种子）单线程耗时：Branch & Bound 0.054 ms、线性归并 MITM 0.209 ms（较 V1 重复排序大幅提速）、FPTAS (ε=0.1) 6.153 ms、Exact DP 8.047 ms。n=22 Pisinger 四域（W_max=500, 12 种子）下 BnB 在强相关上耗时增至 0.288 ms（无相关 0.031 ms），MITM 在子集和上达 1.138 ms。强相关 n=24 FPTAS ε-扫描（12 种子）：ε=0.05→0.50 时中位耗时由 6.407 ms 降至 0.666 ms，中位间隙由 0.00% 升至 0.078%。

## V2 独立对抗评审整改摘要

- 修复 FPTAS 过滤不可行物品后再算 v_max 与单物品兜底，删除废弃的首轮 DP 循环。
- MITM 改用线性双指针归并并保留 Pareto 最优前沿；BnB 强制校验 ok 标志与 w==0 防护。
- Panel B 改用分组对数点图，Panel C 改为 ε-扫描帕累托双轴图并经 view_file 实图复验。

## 参考项目与文献

- http://yalma.fime.uanl.mx/~roger/work/teaching/class_MILP/Docs/1990%20Knapsack%20Problems.pdf
- https://econpapers.repec.org/RePEc:spr:sprbok:978-3-540-24777-7
- https://www.cise.ufl.edu/~sahni/papers/computingPartitions.pdf
- https://dblp.org/pid/83/6027
- https://ndl.iitkgp.ac.in/re_document/acm_dl/1234567_acm/4367
