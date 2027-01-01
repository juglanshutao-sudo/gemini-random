# AnchorHash vs Ketama / Jump / Modulo 任意节点摘除一致性哈希对比实验室

- **项目编号**：`anchor-hash-vs-ketama-jump-mod-shard-lab--gem90m5--p11`（批次 `20270101-gem-90m5` · 槽位 `P11`）
- **分类**：D · 探索性算法与系统基准实验
- **配额标签**：探索研发（官方结论：**有条件成立**）
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3，独立评审 3 次）

## 简介

12 种子配对 t 检验（df=11, N=64→56 任意摘除 8 节点）：AnchorHash 迁移率 12.47%±0.41%（理论最优 12.50%），显著优于 Jump(Reindex) 85.42%（t=-19.37）与 Modulo 96.41%；负载均衡 CV=0.0818 显著优于 Ketama(160) 0.1196（t=-10.04）；纯 Python 延迟 1.10 µs vs Ketama 1.22 µs（t=-0.67 未达显著），官方结论：有条件成立。

## 实证结果与图表

- 官方结论：**有条件成立**（12 种子配对 $t$ 检验，df=11，$|t_{crit}|=2.201$）
- 原始数据：`results.json`
- 可视化图表：`benchmark_plot.png`

## 迭代与独立评审修复（V0 → V3）

- **V0**：去重立项、收集 ≥3 个真实权威参照并确定验证指标。
- **V1**：实现完整程序/实验脚本并运行初始测试与基准采集。
- **V2**：完成 3 份独立评审核查。
- **V3**：根据 3 名独立评审将 AnchorHash get_bucket 哈希盐改为忠实原论文的被删桶编号 b+1、补全 add_bucket() 往返测试、增加空环/非正桶数异常守卫，并统一将 h64 计入 Jump/Modulo 计时循环叠加预热与 3 次中位数降噪。

## 权威参照

- [G. Mendelson et al., AnchorHash: A Scalable Consistent Hash (IEEE/ACM ToN 2021)](https://arxiv.org/abs/1812.09674)
- [J. Lamping & E. Veach, A Fast, Minimal Memory, Consistent Hash Algorithm (Jump Hash, 2014)](https://arxiv.org/abs/1406.2294)
- [D. Karger et al., Consistent Hashing and Random Trees (STOC 1997)](https://dl.acm.org/doi/10.1145/258533.258660)
