# 离线变点检测（SlidingWindow / BinSeg / BottomUp / Exact-DP）12 种子实证研究

- **项目 ID**：`changepoint-window-binseg-bottomup-dp-lab--gem28c5--p13`
- **所属批次**：`20261230-gem-28c5`（槽位 `P13`）
- **类别**：`E` — 探索性多基线 12 种子科学实验研究
- **状态**：已完成（V3，独立评审数：3）
- **入口文件**：`experiment.py`

## 简介

探索性 12 种子（2801–2812）离线变点分割基准，在阶跃变化与短脉冲掩蔽两类时序信号（N=160, K=3）上对比滑动窗、二元分割、自底向上合并与精确动态规划（Exact-DP）的 F1 精度与毫秒级耗时权衡。

## 探索实验官方结论

- **官方结论标签**：`部分成立`
- **复现图表**：见同目录 `benchmark_plot.png` 与 `results.json`

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 3 名独立只读评审员代码与方法学审计。
- **V3**：3 名独立评审 PASS/MINOR 已修复文档字符串脉冲位置笔误（t=72, 86, 125）。step_changes 上 ExactDP F1=1.000 胜 SlidingWindow 0.9722（H1 成立）；short_pulse 上 ExactDP 1.000 仅领先 BinSeg 0.9722 达 +0.0278<0.15（H2 否证）；ExactDP 耗时 12.127ms 慢于 BinSeg 0.331ms（H3 否证），诚实结论：部分成立。

## 快速运行与复现

```bash
python3 experiment.py --self-test && python3 experiment.py
```

## 权威参照（≥ 3 个）

- [Truong, C., Oudre, L., & Vayatis, N. (2020). Selective review of offline change point detection methods. Signal Processing, 167, 107299.](https://doi.org/10.1016/j.sigpro.2019.107299)
- [Killick, R., Fearnhead, P., & Eckley, I. A. (2012). Optimal detection of changepoints with a linear computational cost. JASA, 107(500).](https://doi.org/10.1080/01621459.2012.737745)
- [ruptures: Change point detection in Python — Official Documentation](https://centre-borelli.github.io/ruptures-docs/)
