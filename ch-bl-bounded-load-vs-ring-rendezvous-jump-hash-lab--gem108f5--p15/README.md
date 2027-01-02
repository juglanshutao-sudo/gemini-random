# 有界负载一致性哈希 (CH-BL) vs 虚拟节点环/Rendezvous/JumpHash 偏斜流量对照实验

- **项目编号**：`ch-bl-bounded-load-vs-ring-rendezvous-jump-hash-lab--gem108f5--p15`
- **所属批次**：`20270102-gem-108f5`（P15 / 探索研发与统计对照实验）
- **入口文件**：`experiment.py`
- **当前阶段**：`V3`（已完成 · 3 名独立评审）

## 项目简介

12 独立种子可复现实验（M=32 节点、Zipf α=1.1 偏斜 40,000 请求）：CH-BL(c=1.25) 将峰值负载比严格压制在 1.250（CV=0.281），显著优于 Ring(5.695)、Rendezvous(6.087, t=-15.72) 与 JumpHash(5.551)，但单节点摘除引发 9.78% 溢出重路由（显著高于 Rendezvous 的 2.13%, t=+6.17），诚实判定为【有条件成立】。

## 官方实验结论

- **结论标签**：`有条件成立`
- **统计规范**：12 独立随机种子，双侧配对 t 检验（`df=11`, `t_crit=2.201`, `α=0.05`），完整原始数据见 `results.json`，三联图见 `benchmark_plot.png`。

## V0–V3 迭代摘要

- **V0**：全历史 1,712 项目零重叠立项、权威参照调研与技术规格冻结。
- **V1**：核心源码实现、单元测试/穷举验证或 12 种子实验运行与图表生成。
- **V2**：3 名独立只读子智能体评审，输出缺陷清单与修复意见。
- **V3**：应用 3 名独立评审修复：增加 cap_factor>=1.0 与环遍历终止保护；补充 load_cv_std 误差棒与 Panel 3 非负下界误差棒裁剪；加入 mean_diff 方向检验与已否证分支，并显式记录热键拆分缓存亲和性与 JumpHash 末节点移除权衡。

## 权威参照

- [Mirrokni, Thorup & Zadimoghaddam (2018): Consistent Hashing with Bounded Loads (SODA 2018)](https://arxiv.org/abs/1608.01350)
- [Lamping & Veach (2014): A Fast, Minimal Memory, Consistent Hash Algorithm (Jump Consistent Hash)](https://arxiv.org/abs/1406.2294)
- [Thaler & Ravishankar (1998): Using Name-Based Mappings to Increase Hit Rates (Rendezvous / HRW Hashing)](https://doi.org/10.1109/90.663936)
