# Exploratory Lab: Equal-Memory Streaming Heavy-Hitters (Count-Min vs CM-CU vs Count Sketch vs Space-Saving)

- **项目编号**：`count-min-vs-heavy-hitters-lab--gem15b4--p11`（批次 `20261230-gem-15b4` / 槽位 `P11`）
- **分类**：E · 探索研发与对照实验
- **状态**：已完成（V3，独立评审数：3）
- **入口文件**：`heavy_hitters_lab.py`

## 简介
12-seed streaming frequency estimation benchmark (N=50,000, U=10,000, exact 4,096 B int32 counter budget) comparing Count-Min Standard, CM Conservative Update, Count Sketch, and Space-Saving (k=256). Under Zipf(s=1.2), CM-CU cuts top-50 error by 99.76% vs CM-Std and Space-Saving achieves 0.17% error; under uniform streams, Count Sketch holds -0.45 bias while CM-Std (+172.21) and Space-Saving (+190.0) exhibit strong positive bias. Unanimous 3/3 verdict: 有条件成立.

## 探索研发结论
- **官方结论标签**：`有条件成立`（3 名独立评审全票一致）
- **结果文件**：`results.json`、`benchmark_plot.png`（已视觉检查）

## V0–V3 迭代摘要
- **V0**：零重叠查重（对比 224 个历史项目）并在 `lab/coordination` 完成登记。
- **V1**：实现可运行原型并通过初始单元测试/语法检查。
- **V2**：完成 3 名独立只读子智能体评审。
- **V3**：Switched sketch counter arrays to exact np.int32 (4×256×4 B = 4,096 B), added uniform-stream std_signed_bias error bars, and explicitly logged Space-Saving's key+count memory-parity caveat and +190.0 uniform bias in results.json; 3/3 unanimous verdict: 有条件成立.

## 权威参考
- [Cormode, G. & Muthukrishnan, S. (2005) An Improved Data Stream Summary: The Count-Min Sketch — J. Algorithms](https://doi.org/10.1016/j.jalgor.2003.12.001)
- [Charikar, M., Chen, K. & Farach-Colton, M. (2004) Finding Frequent Items in Data Streams (Count Sketch) — TCS](https://doi.org/10.1016/S0304-3975(03)00400-6)
- [Metwally, A., Agrawal, D. & El Abbadi, A. (2005) Efficient Computation of Frequent and Top-k Elements (Space-Saving) — ICDT](https://doi.org/10.1007/978-3-540-30570-5_27)
