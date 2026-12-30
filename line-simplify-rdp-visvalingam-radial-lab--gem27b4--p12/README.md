# 探索实验室：折线简化算法同顶点数预算对比（Uniform vs Radial vs RDP vs Visvalingam-Whyatt）

- **项目 ID**：`line-simplify-rdp-visvalingam-radial-lab--gem27b4--p12`
- **所属批次**：`20261230-gem-27b4`（槽位 `P12`）
- **类别**：`E` — 探索性多基线多种子对比实验研发
- **当前阶段**：`V3`（已完成，独立评审数：3）
- **入口文件**：`experiment.py`

## 简介

在严格相同 K=25 顶点数预算（N=200）下，跨 12 随机种子对比 Uniform、Radial、RDP（top-K 优先队列）与 Visvalingam-Whyatt 在光滑曲线与尖刺 GPS 轨迹上的最大垂距误差与积分面积失真：RDP 将最大垂距误差降低 56.27%/75.53%（H1 成立），VW 在光滑曲线面积失真优于 RDP（0.14473 < 0.14624，H2 成立），但尖刺最大误差 1.46455 远差于 RDP 0.42383（H3 证伪），诚实结论「部分成立」。

## 探索实验官方结论

- **官方结论标签**：`部分成立`
- **实验数据与图表**：见同目录 `results.json` 与 `benchmark_plot.png`（已执行视觉核查，12 随机种子 `2701..2712` 可完全复现）。

## 复现与验证

```bash
python3 experiment.py --self-test && python3 experiment.py
```

## V0–V3 迭代与独立评审记录

- **V0**：与历史 416 个项目完成零重叠查重并在 `lab/coordination` 登记。
- **V1**：完成核心实现、单元测试/唯一解校验/12 种子对比实验与图表视觉审查。
- **V2**：完成 3 名独立只读子智能体代码与方法学审计。
- **V3**：独立评审 #2 发现 1 个 MAJOR（simplify_radial 在 7/12 尖刺种子仅输出 22–24 顶点而非严格 K=25）；V3 已增加最大径向间距补齐使全部 4 算法严格等预算 K=25，重跑 12 种子并视觉复查新图表，结论维持「部分成立」。

## 权威参照（≥ 3 项）

- [Douglas, D. H. & Peucker, T. K. (1973). Algorithms for the Reduction of the Number of Points. Cartographica](https://doi.org/10.3138/FM57-6770-U75U-7727)
- [Visvalingam, M. & Whyatt, J. D. (1993). Line generalisation by repeated elimination of points. Cartographic Journal](https://doi.org/10.1179/000870493786962263)
- [Ramer-Douglas-Peucker algorithm — Wikipedia](https://en.wikipedia.org/wiki/Ramer%E2%80%93Douglas%E2%80%93Peucker_algorithm)
