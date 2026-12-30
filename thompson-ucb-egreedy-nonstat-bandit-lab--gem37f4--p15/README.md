# 突变非平稳多臂老虎机（UCB1/Discounted-UCB/SW-TS/EpsGreedy）12 种子对照实验室

- **项目 ID**：`thompson-ucb-egreedy-nonstat-bandit-lab--gem37f4--p15`
- **所属批次**：`20261231-gem-37f4`（槽位 `P15`，类别 `D` — 探索研发与对照基准实验室）
- **当前阶段**：`V3`（已完成）
- **入口文件**：`experiment.py`
- **独立评审**：3 名独立只读评审员

## 项目简介
在 12 种子 8 臂 3 阶段突变非平稳环境（T=1200）中，原假设预期遗忘型算法优于平稳 UCB1，但实测平稳 UCB1 累积遗憾最低（119.90），显著击败 SW-TS（183.84, t=+9.607）与 Discounted-UCB（277.50, t=+22.115），EpsGreedy 为 424.19。根因是阶段切换将低拉动次优臂提升为新最优臂，UCB1 靠探索项迅速发现且避免重复探索旧劣臂，而短遗忘窗（W=120, γ=0.992）持续过度探索。官方结论：已否证。

## 探索实验结论
- **官方结论标签**：`已否证`
- **独立评审人次**：3 名独立只读评审员
- **实验产物**：`experiment.py`、`results.json`、`benchmark_plot.png`

## V0–V3 迭代记录
- **V0**：完成零重叠核查、3+ 真实权威参照调研与 `lab/coordination` 登记。
- **V1**：完成核心实现与真实运行验证。
- **V2**：组织 3 名独立只读子智能体进行代码/安全/统计审计。
- **V3**：3 名独立评审全票 PASS：证实反转结果系真实机制（切换提升低拉动臂 + 遗忘窗过度探索），确认已否证结论严谨诚实，且更新后的 FALSIFIED 基准图表经视觉复核无遮挡。

## 权威参照
- [Garivier, A. & Moulines, E. (2011) — On Upper-Confidence Bound Policies for Switching Bandit Problems, ALT](https://arxiv.org/abs/0805.3415)
- [Trovo, F. et al. (2020) — Sliding-Window Thompson Sampling for Non-Stationary Settings, JAIR 68](https://www.jair.org/index.php/jair/article/view/11407)
- [Lattimore, T. & Szepesvári, C. (2020) — Bandit Algorithms, Cambridge University Press](https://tor-lattimore.com/downloads/book/book.pdf)
