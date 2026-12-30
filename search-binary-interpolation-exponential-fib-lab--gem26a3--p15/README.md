# 有序数组查找算法对比实验室：二分 vs 插值 vs 指数 vs 斐波那契（均匀与三次偏态）

- **项目 ID**：`search-binary-interpolation-exponential-fib-lab--gem26a3--p15`
- **所属批次**：`20261230-gem-26a3`（槽位 `P15`）
- **类别**：`E` — 探索性多基线多种子对比实验研发
- **状态**：`已完成 (V3)`
- **独立评审人数**：`3`
- **主入口**：`experiment.py`
- **官方探索结论**：`部分成立`


## 简介

在 N=65,536 有序数组、2,000 次查询、12 随机种子下对比 4 种查找算法的平均探测次数；均匀分布下插值查找比二分减少 73.44% 探测（3.962 vs 14.916，H1 成立），但在三次偏态数组上插值退化为二分的 6.44×（96.064 vs 14.920，H2 否证），诚实结论「部分成立」。

## 实验结果图表

![Benchmark Plot](benchmark_plot.png)

## V2 独立评审与 V3 修复复验

3 名独立评审一致 PASS：四查找算法零除保护与命中校验完备，12 种子探测均值完全复现，客观记录插值查找边界读取计数口径与仅命中查询范围。

## 权威参考资料

- [Perl, Y., Itai, A., & Avni, H. (1978). Interpolation Search — A Log Log N Search. CACM](https://doi.org/10.1145/359545.359557)
- [Bentley, J. L. & Yao, A. C. (1976). An almost optimal algorithm for unbounded searching. IPL](https://doi.org/10.1016/0020-0190(76)90071-5)
- [Knuth, D. E. (1998). The Art of Computer Programming, Vol. 3: Sorting and Searching](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
