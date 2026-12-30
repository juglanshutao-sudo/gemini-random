# Bertsekas ε-缩放拍卖算法 vs 纯 Python 匈牙利 / C++ JV / 贪心指派 12 种子实验室

- **项目编号**：`auction-bertsekas-hungarian-lsa-lab--gem42m9--p13`（批次 `20261231-gem-42m9` / 槽位 `P13`）
- **分类**：`D` — 探索研发与对照基准实验室
- **入口文件**：`experiment.py`
- **探索研发**：是（3 名独立评审）
- **真实需求证据**：否
- **官方科学结论**：`有条件成立`

## 项目简介

12 种子 n=45 线性指派对决：Bertsekas ε-缩放拍卖在欧氏与均匀代价矩阵均达到 0.00000% 最优间隙（完胜全局/逐行贪心 18%–116% 间隙），且显著快于同语言纯 Python 匈牙利算法 (3.1087ms vs 5.0838ms 欧氏；2.7294ms vs 3.9787ms 均匀)，但慢于编译型 C++ SciPy JV (~0.05ms)。官方结论：有条件成立。

## V0–V3 迭代与评审修复记录

- **V0**：历史全库 656 项零重叠核验与 `lab/coordination` 登记。
- **V1**：完成可运行实现、单元测试/数值验证与基准实验。
- **V2**：接受 3 名独立只读子智能体评审。
- **V3**：根据三名评审意见补齐 n==1 边界保护、按代价量纲与 n 自适应缩放 eps_final，并新增同语言纯 Python 匈牙利基线剥离解释器开销，结论更新为「有条件成立」。

## 实验结果图表

![Benchmark Plot](benchmark_plot.png)


## 权威参考资料

- [Bertsekas, D. P. (1988) — The Auction Algorithm: A Distributed Relaxation Method, Annals of OR](https://link.springer.com/article/10.1007/BF02288322)
- [Jonker & Volgenant (1987) — A Shortest Augmenting Path Algorithm for Dense and Sparse Linear Assignment](https://link.springer.com/article/10.1007/BF02278710)
- [SciPy Optimize — linear_sum_assignment](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linear_sum_assignment.html)
