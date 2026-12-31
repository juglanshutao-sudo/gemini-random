# 布谷鸟哈希 vs 线性探测/Robin Hood/拉链法最坏查找与相变阈值探索实验

- **批次 / 槽位**：`20261231-gem-72u6` / `P12`
- **分类**：D · 探索性算法与系统科学基准实验
- **状态**：已完成（`V3`）
- **独立评审数**：3 名
- **官方结论标签**：`有条件成立`
- **入口文件**：`experiment.py`

## 项目简介

12 种子（20267221–20267232）跨负载因子 α∈{0.40, 0.75, 0.90}（M=2048）对比实验：2-表无重哈希 Cuckoo 在 α=0.40 实现 0.0% 插入失败且驻留键最坏探测恒为 2.0（Linear 8.67 / RobinHood 4.42 / Chaining 3.58）；超过相变阈值 α≈0.50 后插入失败率升至 4.88% (α=0.75) 与 11.34% (α=0.90)，Linear 最坏探测飙升至 187.17。官方结论：有条件成立。

## 实测验证结果

python3 experiment.py 12 种子全通过，verdict=有条件成立，视觉核查 benchmark_plot.png 清晰无重叠。

## 实验图表

![Benchmark Plot](benchmark_plot.png)

## 独立评审与 V3 修复记录

- **V2 独立评审**：3 名独立评审员（A/B/C 均评建议修复后通过）：指出高负载下 Cuckoo 查未插入键按 2 探测存在口径不对称、results.json 缺少标准差、双面板缺误差棒且左图线性纵轴压扁小柱。
- **V3 修复与复验**：改为严格从表内实际驻留键采样命中探测（与 fail_rate 彻底解耦）、补充全部标准差与误差棒、左图改用对数纵轴并动态绑定 verdict_en，重跑 12 种子并视觉验收图表无重叠。

## 参考资料

- [Pagh, R. & Rodler, F. F. (2004) — Cuckoo Hashing, Journal of Algorithms 51(2)](https://www.sciencedirect.com/science/article/pii/S0196677403001925)
- [Celis, P., Larson, P.-Å. & Munro, J. I. (1985) — Robin Hood Hashing, FOCS](https://ieeexplore.ieee.org/document/4568160)
- [Knuth, D. E. — The Art of Computer Programming, Vol. 3: Sorting and Searching (Hashing)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
