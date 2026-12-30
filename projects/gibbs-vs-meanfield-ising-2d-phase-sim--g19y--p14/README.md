# 二维 Ising 铁磁相变采样模拟器 (Wolff Cluster vs Gibbs vs Metropolis vs Mean-Field)

- **槽位 / 批次**: `P14` / `20261230-g19y`
- **分类**: `E` | **探索研发**: `否` | **真实需求**: `否`
- **入口**: `src/ising_sim.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

二维铁磁 Ising 模型相变与临界慢化对比模拟器，在 Onsager 精确临界温度 T_c = 2/ln(1+√2) ≈ 2.269 附近定量对比 Wolff 团簇更新、棋盘 Gibbs 采样、单自旋 Metropolis 扫描与平均场（Mean-Field, T_c^MF=4.0）近似的磁化强度与自相关时间。

## 核心机制

实现单步 Wolff 团簇翻转（p_add = 1−exp(−2βJ)）、红黑棋盘并行 Gibbs 与单自旋 Metropolis 扫描，并计算截断积分自相关时间以直观展现 Wolff 对临界慢化的消除。

## V2–V3 实测结果与验收结论

V2 补齐标准单自旋 Metropolis 扫描与温度/尺寸边界校验，单元测试验证低温强磁化、高温无序相以及 Wolff 在 T_c 附近显著低于单自旋更新的自相关时间。

## V2 独立对抗评审整改摘要

- 新增标准单自旋 Metropolis 扫描函数，补全与 Wolff 团簇及棋盘 Gibbs 的三方对照。
- 加入 T≤0 与晶格尺寸 L<2 参数边界校验。

## 参考项目与文献

- https://link.aps.org/doi/10.1103/PhysRev.65.117
- https://link.aps.org/doi/10.1103/PhysRevLett.62.361
- https://pubs.aip.org/aip/jcp/article/21/6/1087/202680/Equation-of-State-Calculations-by-Fast-Computing
- https://academic.oup.com/biomet/article-abstract/57/1/97/284580
