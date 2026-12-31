# Count-Sketch vs Count-Min Sketch 与 Space-Saving 等预算频次估计 12 种子探索实验

- **项目编号**：`count-sketch-vs-cms-spacesaving-exact-lab--gem60f3--p13`（20261231-gem-60f3 · P13）
- **所属类别**：D · 探索研发与多基线算法实证实验室
- **入口文件**：`experiment.py`
- **探索研发**：是（3 名独立评审）
- **真实需求证据**：否
- **官方实验结论**：`有条件成立`
- **当前状态**：已完成（V3）

## 项目简介

在 256 逻辑槽位预算（d=4×w=64 vs Space-Saving k=128）、12 种子 × 3 数据流工况（带符号 Turnstile 流、重尾 Zipf α=1.2、平坦 Zipf α=0.6）上评估 Top-50 频次 MAE 与有符号偏差。Count-Sketch 全工况近零偏差并在平坦 Zipf 上显著优于 CMS（MAE 14.492 vs 57.157, t=-23.436）且在 Turnstile 流显著优于仅支持插入的 Space-Saving（4.379 vs 5.577, t=-2.580）；但在正重尾 Zipf 上 Space-Saving 显著胜出（1.202 vs 22.539, t=3.041）。官方结论：有条件成立。

## 基准对比图表

![Benchmark Plot](benchmark_plot.png)

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 944 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、自测/基准脚本与首轮验证。
- **V2（独立评审）**：3 名独立评审员（A/B/C）评定 PASS：评审员 C 逐比特复现全部 12 种子 MAE 与有符号偏差；建议清理未使用的 `import hashlib`、将 `import bisect` 移至顶部并在文档中说明逻辑槽位预算与 Space-Saving 仅插入适用边界。
- **V3（修复复验）**：清理冗余导入并规范顶部导入，更新图表标题为 `256-Slot Budget`，复跑 12 种子实验确认数值零漂移、零警告，视觉检查图表清晰。

## 复验结果

运行 `python3 -W default experiment.py` 零警告通过，12 种子结果与 V2 评审员复现值完全一致。

## 权威参照（≥3）

- [Charikar, M., Chen, K., & Farach-Colton, M. (2002) — Finding Frequent Items in Data Streams, ICALP 2002](https://link.springer.com/chapter/10.1007/3-540-45465-9_59)
- [Cormode, G. & Muthukrishnan, S. (2005) — An Improved Data Stream Summary: The Count-Min Sketch, J. Algorithms 55(1):58–75](https://www.sciencedirect.com/science/article/pii/S0196677403001913)
- [Metwally, A., Agrawal, D., & El Abbadi, A. (2005) — Efficient Computation of Frequent and Top-k Elements in Data Streams (Space-Saving), ICDT 2005](https://link.springer.com/chapter/10.1007/978-3-540-30570-5_27)
