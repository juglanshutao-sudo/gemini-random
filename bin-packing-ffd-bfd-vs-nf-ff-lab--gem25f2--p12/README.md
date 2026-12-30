# 探索实验：一维装箱算法 NF vs FF vs FFD vs BFD (`bin-packing-ffd-bfd-vs-nf-ff-lab--gem25f2--p12`)

- **批次**：`20261230-gem-25f2`（槽位 `P12`）
- **类别**：`E` — 探索研发与实证基准实验
- **入口文件**：`experiment.py`
- **独立评审人数**：3 名
- **官方结论**：`部分成立`

## 简介
12 种子对比 Next-Fit、First-Fit、FFD 与 BFD 在 Uniform 与 Bimodal 流上的装箱数与下界偏差；FFD/BFD 在 Uniform 上仅超连续下界 0.577%，但在 Bimodal 上因 200 个 >0.5 大件的鸽巢离散下界（OPT=200）导致相对连续体积下界偏差 5.685%（相对离散下界为 0.0%）。官方结论：部分成立。

## V0–V3 迭代与复验记录
- **V0**：完成与历史 384 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：完成可运行原型、自动化自检/数值验证脚本。
- **V2**：接受 3 名独立子智能体只读代码与方法学审查。
- **V3**：保留原始连续下界假说（严禁事后移动靶心，诚实维持「部分成立」），并按 3 名独立评审建议新增离散鸽巢下界指标（gap_over_discrete_lb_mean_pct=0.0%）及 BFD 显式校验。

## 参考资料
- [Johnson (1973), Near-Optimal Bin Packing Algorithms (MIT PhD Thesis)](https://dspace.mit.edu/handle/1721.1/57819)
- [Coffman, Garey & Johnson (1996), Approximation Algorithms for Bin Packing: A Survey](https://dl.acm.org/doi/10.5555/241938.241940)
- [Dosa (2007), The Tight Bound of First Fit Decreasing Bin-Packing Algorithm is FFD(I) <= 11/9 OPT(I) + 6/9](https://link.springer.com/chapter/10.1007/978-3-540-74450-4_1)
