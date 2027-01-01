# Apple PackBits RLE vs 朴素 RLE / MTF+PackBits / Raw 12 种子无损压缩探索实验

- **项目编号**: `packbits-rle-vs-naive-rle-mtf-raw-lab--gem105c2--p12`
- **批次**: `20270102-gem-105c2`（槽位 `P12`）
- **分类**: D · 探索研发与对照实验
- **入口文件**: `experiment.py`
- **当前阶段**: V3（已完成，独立评审 3 名）

## 项目简介

12 种子全量无损往返断言实验：高熵随机数据下 PackBits 仅膨胀至 1.0078x（朴素 RLE 灾难性膨胀至 1.9929x，t=1487.22）；稀疏位图 PackBits 达 0.0865x；重复令牌结构化日志上 MTF+PackBits 降至 0.6943x（优于纯 PackBits 的 0.9363x，t=25.76）。官方结论：成立。

## 探索实验官方结论

- 官方结论标签：**成立**
- 独立评审数量：**3 名**（Reviewer-A / Reviewer-B / Reviewer-C）
- 实验结果图表：`benchmark_plot.png` 与 `results.json`

## V0—V3 迭代记录

1. **V0**: 完成全历史 1,664 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
2. **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
3. **V2**: 3 名独立评审（A/B/C）全部 PASS：无损往返边界全过；建议显式处理 0x80 NOP 与截断流校验、在 results.json 保存 per_seed 原始数组并标注日志语料特征，图表补充误差棒与数值标签。
4. **V3**: packbits_decode 新增 0x80 NOP 分支与截断长度异常校验，results.json 保存 per_seed 与语料说明，重绘带 Mean ± SD 误差棒与 3 位小数数值标签的图表并通过视觉检查。

## 权威参照（≥ 3 项）

- [Apple Technical Note TN1023 — Understanding PackBits](https://web.archive.org/web/20080705155158/http://developer.apple.com/technotes/tn/tn1023.html)
- [Bentley, J. L. et al. (1986) — A Locally Adaptive Data Compression Scheme (Move-To-Front, CACM)](https://doi.org/10.1145/5684.5688)
- [TIFF 6.0 Specification — Section 9: PackBits Compression](https://www.itu.int/itudoc/itu-t/com16/tiff-fx/docs/tiff6.pdf)
