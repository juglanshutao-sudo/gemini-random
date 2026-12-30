# 迭代式 Tarjan SCC 线性时间 2-SAT 求解器与冲突环证据引擎

- **项目编号**：`two-sat-tarjan-implication-engine--gem35d2--p16`
- **批次与槽位**：`20261231-gem-35d2` / `P16`（类别 E：经典数据结构与核心算法引擎）
- **入口文件**：`two_sat_engine.py`
- **独立评审份数**：1
## 摘要

实现无递归栈溢出的迭代式 Tarjan 强连通分量 2-SAT 线性时间求解引擎，支持拓扑真值赋值与不可满足实例的蕴含图冲突环最短路径证据提取，通过 1000 组暴力真值对拍及 10,000 变量 0.015s 压测。

## 迭代记录（V0—V3）

- **V0**：零重叠立项与协调分支登记。
- **V1**：核心代码实现、自动化验证与基准实验。
- **V2**：独立评审员 #2 核验迭代 Tarjan SCC 正确性、n=0 与 n=1 自矛盾边界条件，判定 PASS，建议将两项边界用例写入 --self-test。
- **V3**：在 --self-test 中新增 n=0 空公式与 n=1 自矛盾断言并全量复验通过（1000/1000 对拍 + 10k 压测 0.015s）。

## 权威参照

- [Aspvall, B., Plass, M. F., & Tarjan, R. E. (1979) — A linear-time algorithm for testing the truth of certain quantified boolean formulas, IPL](https://doi.org/10.1016/0020-0190(79)90002-4)
- [Tarjan, R. E. (1972) — Depth-first search and linear graph algorithms, SIAM J. Comput.](https://doi.org/10.1137/0201010)
- [CP-Algorithms — 2-SAT Implication Graph & Strongly Connected Components](https://cp-algorithms.com/graph/2SAT.html)
