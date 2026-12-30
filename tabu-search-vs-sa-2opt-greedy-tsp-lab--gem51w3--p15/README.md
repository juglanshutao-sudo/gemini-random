# Tabu Search 禁忌搜索 vs 模拟退火、多起点 2-Opt 与最近邻 TSP 探索实验

- **批次 / 槽位**：`20261231-gem-51w3` / `P15`
- **类别**：D · 探索研发与多基线统计基准实验
- **状态**：已完成（V3）
- **独立评审数**：3
- **官方结论标签**：`已否证`
- **入口文件**：`experiment.py`

## 简介
在 N=36 城市 2D 欧氏 TSP（3 工况 × 12 种子，等评估预算 45,000 次 2-opt 增量评估）上对比单起点全邻域 Tabu Search、模拟退火 SA、多起点 2-Opt 与最近邻贪心。官方结论：已否证（Tabu 显著优于 Greedy-NN，但在 45,000 预算下仍未显著击败 SA 或多起点 2-Opt，R2/R3 均值反略落后于多起点 2-Opt 495.2/378.1）。

## V3 独立评审修复与复验
响应评审 [MED] 意见：将评估预算由 16,000 提至 45,000 并修正 SA 跳过边界不退还步数的漏洞，重跑 12 种子证实单起点全邻域 Tabu 仍不及多起点 2-Opt，诚实维持已否证结论。

## 权威参照
- [Glover (1989) — Tabu Search — Part I, ORSA Journal on Computing](https://doi.org/10.1287/ijoc.1.3.190)
- [Kirkpatrick, Gelatt & Vecchi (1983) — Optimization by Simulated Annealing, Science](https://doi.org/10.1126/science.220.4598.671)
- [Johnson & McGeoch (1997) — The Traveling Salesman Problem: A Case Study in Local Optimization](https://www.cs.ubc.ca/~hutter/previous-earg/EmpAlgReadingGroup/TSP-JohMcg97.pdf)
