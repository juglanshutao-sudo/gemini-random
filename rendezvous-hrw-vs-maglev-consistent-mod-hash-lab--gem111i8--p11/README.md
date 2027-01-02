# Rendezvous (HRW) vs Maglev / 64-虚拟节点一致哈希 / 取模哈希 12 种子负载均衡探索实验

- **项目 ID**: `rendezvous-hrw-vs-maglev-consistent-mod-hash-lab--gem111i8--p11`
- **所属批次**: `20270102-gem-111i8`（槽位 `P11`，类别 `D · 探索研发与对照实验`）
- **入口文件**: `experiment.py`
- **当前状态**: `已完成（V3）`｜**独立评审**: `3 名`
- **官方实验结论**: **成立**

## 项目简介

12 种子对照实验（M=20 节点, N=10,000 键, df=11, t_crit=2.201）：HRW 稳态 CV=0.06939±0.01154 显著优于 Ring-64（0.13003±0.02453, t=-6.6361）且与 Maglev（0.06400）无显著劣势；单节点移除重映射率 HRW=0.04960 较取模（0.95125）低 19.18×（t=-603.58）且显著低于 Maglev（0.07444, t=-13.22）；20% 节点震荡重映射率 HRW=0.20125 优于 Maglev（0.22442, t=-8.98）与取模（0.79731, t=-246.75）。官方结论：成立。

## 复现与基准可视化

运行 `python3 experiment.py` 可在 12 个固定随机种子上完整复现 `results.json` 与 `benchmark_plot.png`。

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与独立评审记录

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 3 名独立评审（A/C PASS，B MAJOR_FIX）：A/C 确认 12 种子数值精确复现且图表清晰；B 指出空节点列表 nodes=[] 传入 build_maglev_table/assign_hrw/assign_modulo 会触发 ZeroDivisionError/IndexError。
- **V3**: 在 build_maglev_table、assign_hrw、assign_modulo 入口添加严格空列表 ValueError 守卫，边界测试与 12 种子重跑全项通过（结论维持「成立」）。

## 权威参照（≥ 3 条）

- [Thaler, D. G. & Ravishankar, C. V. (1998) — Using Name-Based Mappings to Increase Hit Rates (IEEE/ACM Trans. Networking)](https://doi.org/10.1109/90.663936)
- [Eisenbud, D. E. et al. (2016) — Maglev: A Fast and Reliable Software Network Load Balancer (USENIX NSDI)](https://www.usenix.org/conference/nsdi16/technical-sessions/presentation/eisenbud)
- [Karger, D. et al. (1997) — Consistent Hashing and Random Trees (ACM STOC)](https://doi.org/10.1145/258533.258660)
