# 两级分层时间轮 vs 最小堆与有序列表定时器调度器对照基准实验

- **项目 ID**: `hierarchical-timing-wheel-vs-minheap-sortedlist-timer-lab--gem114m1--p15`
- **所属批次**: `20270102-gem-114m1`（槽位 `P15`）
- **分类**: D. 探索研发与对照基准实验室
- **当前状态**: 已完成（`V3`，独立评审 3 份）

## 简介与核心验证

12 种子定时器调度实验（100% 触发集合一致性断言，df=11, t_crit=2.201）：在密集场景（8,000 定时器/2,000 tick，35% 取消率）下，两级分层时间轮均值 4.98 ms优于最小堆 7.01 ms（t=1.97）与有序列表 7.91 ms（t=2.18），但受 Python 解释器抖动影响未达 t_crit=2.201；在稀疏长跨度场景（300 定时器/20,000 tick）下，时间轮空转显著慢于最小堆（1.49 ms vs 0.15 ms，t=-7.95）。官方结论：部分成立。

## 探索实验与官方结论

- **官方结论标签**：`部分成立`
- **实验协议**：12 组固定随机种子、多基线对照、双侧配对 $t$ 检验（$\text{df}=11, t_{\text{crit}}=2.201$）、3 次中位数防抖计时与结果持久化至 `results.json`。
- **独立评审**：3 名独立只读子智能体评审完成代码、方法学与图表视觉复验。

![Benchmark Plot](benchmark_plot.png)

## 运行与验证

```bash
python3 experiment.py
```

## V0–V3 迭代记录

- **V0**: 完成历史 1,808 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**: 完成核心源码、自测验证脚本及探索实验图表。
- **V2**: 完成 3 名独立只读子智能体评审。
- **V3**: 综合 3 名独立评审意见：在时间轮 schedule/_place 补齐 delta>=65536 溢出守卫与自测断言、清理冗余变量、引入预热与 3 次中位数计时、补齐 SortedList 配对 t 检验并将 Panel C 扩展至 12 种子带误差棒，视觉复验通过，官方结论「部分成立」。

## 权威参照

- [Varghese, G. & Lauck, T. (1987) — Hashed and Hierarchical Timing Wheels: Data Structures for the Efficient Implementation of a Timer Facility, ACM SOSP 1987](https://doi.org/10.1145/41457.37504)
- [Linux Kernel Documentation — Timer Wheel Implementation (kernel/time/timer.c)](https://www.kernel.org/doc/html/latest/timers/index.html)
- [Apache Kafka — Purgatory & Hierarchical Timing Wheels Design](https://www.confluent.io/blog/apache-kafka-purgatory-hierarchical-timing-wheels/)
