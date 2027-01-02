# NitroSketch (SIGCOMM 2019) 几何跳步子采样 vs CountSketch / CMS / 精确计数对照实验

- **项目 ID**: `nitro-sketch-vs-cms-countsketch-exact-lab--gem110h7--p13`
- **批次**: `20270102-gem-110h7`（槽位 `P13`，类别 `D · 探索研发与统计对照实验`）
- **入口文件**: `experiment.py`
- **探索研发项目**: 是
- **真实需求证据**: 否
- **独立评审人数**: 3 名独立只读子智能体
- **官方结论标签**: **【部分成立】**

## 项目概述

12 独立种子可复现实验（N=40,000 Zipf(α=1.2) 数据流，d=5, w=1024, p=0.25，V3 对齐对称 update_stream 计时）：NitroSketch 显著快于全量 CountSketch（24.28 ms vs 43.82 ms, t=-55.14）并保持 Top-50 重流 MRE=5.40% (<10% 阈值)，且 L1 尾部误差与全量 CountSketch 无显著恶化（0.866 vs 0.874, t=-1.39）；但纯 Python 下 math.log 几何跳步开销使加速比定格在 1.80×（未达到假设设定的 ≥2.0× 门槛）。官方结论：【部分成立】。

## 探索实验与图表

本实验采用 12 独立随机种子（`101..112`）与配对 $t$ 检验（$df=11, t_{\text{crit}}=2.201$），原始汇总指标见 `results.json`，基准对照图见 `benchmark_plot.png`。

![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与独立评审修复记录

- **V0**: 完成全历史 1,744 项目零重叠立项、真实权威参照调研与规格冻结。
- **V1**: 完成核心代码、自动化自测/求解器或 12 种子对照实验与图表。
- **V2**: 经 3 名独立只读子智能体代码与统计/视觉审查。
- **V3**: 根据 3 名独立评审意见：移除死变量 self.next_skip 与 row=0；为 CountMinSketch 和 CountSketch 补齐对称的 update_stream(stream) 以消除函数调用开销偏差；复跑 12 种子得到公平加速比 1.80×（24.28 ms vs 43.82 ms），诚实维持【部分成立】并视觉复检新图表。

## 权威参照（≥3）

- [Liu et al. (2019): NitroSketch: Robust and General Sketch-based Monitoring in Software Switches (ACM SIGCOMM 2019)](https://dl.acm.org/doi/10.1145/3341302.3342076)
- [Charikar, Chen & Farach-Colton (2002): Finding Frequent Items in Data Streams (CountSketch, ICALP 2002)](https://link.springer.com/chapter/10.1007/3-540-45465-9_59)
- [Cormode & Muthukrishnan (2005): An Improved Data Stream Summary: The Count-Min Sketch and its Applications (Journal of Algorithms)](https://doi.org/10.1016/j.jalgor.2003.12.001)
