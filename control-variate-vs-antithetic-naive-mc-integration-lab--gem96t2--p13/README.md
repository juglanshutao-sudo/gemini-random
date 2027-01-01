# 控制变量法 (Control Variate) vs 对偶变量 / 分层采样 / 朴素蒙特卡洛积分 12 种子对照实验

- **项目编号**：`control-variate-vs-antithetic-naive-mc-integration-lab--gem96t2--p13`
- **所属批次**：`20270101-gem-96t2` (`gem96t2` · `P13`)
- **类别**：`D` — 探索性统计与流式矩阵算法对照实验
- **入口文件**：`experiment.py`
- **阶段与状态**：`V3` · `已完成`
- **独立评审人数**：`3` 名
- **官方实验结论**：`有条件成立`

## 项目概述

12 种子精确解析对照实验（N=2000, 40 reps/seed）：平滑被积函数 exp(x)cos(πx/4) 上线性控制变量法（split-half 无偏 β*）实现 VRF=192.73x（优于朴素 MC t=33.1841，但低于 20 层分层采样 388.9x）；高频振荡函数 exp(x)cos(6πx) 上线性相关破裂，控制变量法 VRF 降至 0.96x，对偶变量因偶对称正相关反而放大方差（VRF=0.52x），分层采样仍保持 12.29x。官方结论：有条件成立。

## V0–V3 迭代记录

- **V0**：完成全历史 1,520 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验并生成初始图表。
- **V2**：组织 3 名独立只读子智能体评审，逐行核查算法保真度、安全边界与实验统计严谨性。
- **V3**：响应 3 名独立评审（A/B/C）：将 VRF 修正为严格 MSE 均值比 E[MSE_naive]/E[MSE_method]，补充高频振荡场景 Naive vs CV 配对 t 检验，并明文解释 cos(6π(1-x))=cos(6πx) 导致对偶变量 VRF<1 的数学机理，12 种子复验及图表视觉检查通过。

## 实验基准图表

![Benchmark Plot](benchmark_plot.png)

## 真实权威参照

- [Art B. Owen, Monte Carlo Theory, Methods and Examples (Stanford Univ., Ch. 8 Control Variates)](https://artowen.su.domains/mc/)
- [Paul Glasserman, Monte Carlo Methods in Financial Engineering (Springer, 2003)](https://link.springer.com/book/10.1007/978-0-387-21617-1)
- [S. Asmussen & P. W. Glynn, Stochastic Simulation: Algorithms and Analysis (Springer, 2007)](https://link.springer.com/book/10.1007/978-0-387-69033-9)
