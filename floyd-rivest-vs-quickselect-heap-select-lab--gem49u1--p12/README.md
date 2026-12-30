# Floyd-Rivest SELECT vs 二路 Hoare Quickselect、BFPRT 与堆 Top-k 比较次数探索实验

- **项目编号**：`floyd-rivest-vs-quickselect-heap-select-lab--gem49u1--p12`（批次 `20261231-gem-49u1` · 槽位 `P12`）
- **类别**：D · 探索研发与多基线统计基准实验
- **入口文件**：`experiment.py`
- **当前状态**：已完成（V3） · 独立评审数：3

## 简介
在 n=10,000（3 工况 × 12 种子 4901..4912）精确插桩比较次数，对比 Floyd-Rivest SELECT、二路 Hoare 三数取中 Quickselect、BFPRT 与大小 k+1 最大堆 Top-k。官方结论：有条件成立（R1 中位数降 27.7%、R3 重复键降 13.4%，但 R2 极端 k=10 下 Heap-TopK 以 1.036n 显著反超 1.117n, t=+11.45）。

## 探索实验官方结论
- **官方结论标签**：**有条件成立**（12 种子 `4901..4912`，配对 $t$ 检验 `df=11, t_crit=2.201`）
- **结果数据与图表**：`results.json`、`benchmark_plot.png`（已视觉复验无遮挡）

## V3 评审修复与验证记录
采纳 3 名评审意见：将 Quickselect-Med3 由 3-way 改为同口径 2-way Hoare 分区消除比较次数偏倚、去重 _fr_rec 并补充越界校验，复验结论保持有条件成立。

## 权威参照
- [Floyd & Rivest (1975) — Expected Time Bounds for Selection (CACM 18:3)](https://doi.org/10.1145/360680.360691)
- [Blum, Floyd, Pratt, Rivest & Tarjan (1973) — Time Bounds for Selection (JCSS)](https://doi.org/10.1016/S0022-0000(73)80033-9)
- [Hoare (1961) — Algorithm 65: FIND (CACM 4:7)](https://doi.org/10.1145/366622.366647)
