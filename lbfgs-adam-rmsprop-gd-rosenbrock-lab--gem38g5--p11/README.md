# 12 维非凸 Rosenbrock 优化器（L-BFGS/Adam/RMSProp/Momentum-GD）12 种子对照实验室

- **项目 ID**：`lbfgs-adam-rmsprop-gd-rosenbrock-lab--gem38g5--p11`
- **所属批次**：`20261231-gem-38g5`（槽位 `P11`，类别 `D` — 探索研发与对照基准实验室）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`experiment.py`
- **独立评审**：3 名独立只读评审员

## 项目简介
在 12 种子 12 维非凸 Rosenbrock 狭谷上等预算（300 次梯度评估，L-BFGS 线搜索全额计入）对比 4 种优化器。L-BFGS 均值 log10(loss) 达 -8.8498（中位原始损失 0.00000，9/12 种子收敛至 <1e-6，3/12 落入经典局部极小值 ≈3.99），显著优于 Momentum-GD（-1.0562, t=-4.894）、RMSProp（+0.8115, t=-5.908）与 Adam（+0.9611, t=-5.979）。官方结论：成立。

## 探索实验结论
- **官方结论标签**：`成立`
- **独立评审人次**：3 名独立只读评审员
- **实验产物**：`experiment.py`、`results.json`、`benchmark_plot.png`

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 3 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：3 名独立评审确认公式、预算公平性与成立结论稳健，并提醒 L-BFGS 存在 9/12 全局收敛 vs 3/12 经典局部极小值（f≈3.99）的双峰分布特征；V3 已将该双峰收敛率与调参说明完整记录于技术报告。

## 权威参照
- [Nocedal, J. & Wright, S. J. (2006) — Numerical Optimization (2nd Ed.), Ch. 7 L-BFGS](https://link.springer.com/book/10.1007/978-0-387-40065-5)
- [Kingma, D. P. & Ba, J. (2015) — Adam: A Method for Stochastic Optimization, ICLR](https://arxiv.org/abs/1412.6980)
- [Rosenbrock, H. H. (1960) — An Automatic Method for Finding the Greatest or Least Value of a Function](https://academic.oup.com/comjnl/article/3/3/175/345501)
