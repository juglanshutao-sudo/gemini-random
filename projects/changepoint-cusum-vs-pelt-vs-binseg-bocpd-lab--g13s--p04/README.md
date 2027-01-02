# 时间序列变点检测算法实验室 (CUSUM vs PELT vs BinSeg vs BOCPD)

- **批次 / 槽位**: `20261230-g13s` / `P04`
- **类别 / 标签**: `E` / 探索研发
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/run_benchmark.py`
- **独立评审**: 3 独立评审 (R&D Fairness / Math-Code / Stats-Charts)
- **视觉复验**: `passed_real_png_visual_inspection`

## 项目简介

对比离线最优剪枝动态规划 PELT、贪心二分分割 BinSeg、在线序贯统计检验 CUSUM 与贝叶斯在线变点检测 BOCPD（Normal-Inverse-Gamma 共轭预测），在均值突变、方差突变与零变点平稳对照组上评估 F1、检测延迟、误报率与运行耗时。

## 核心机制

采用均值中心化前缀和（shift-invariant）防止大偏移数值精度灾难；对在线检测器执行严格因果流式估计（杜绝使用未来全局均值/方差泄露）与因果后变点匹配窗口；以 scipy.special.gammaln 矢量化加速 BOCPD 学生 t 预测密度。

## V2–V3 实测结果与验收结论

10 种子（T=320, 容差窗口 14, 严格因果在线评估）实测：均值突变上 PELT（F1=1.000, 8.901ms）、BinSeg（F1=1.000, 1.294ms）与 BOCPD（F1=1.000, 延迟 0.33 步, 14.206ms，较 V1 提速 >2.3x）表现最优，流式 CUSUM F1=0.8571（0.155ms）；方差突变上 PELT 保持 F1=1.000（10.968ms），BinSeg 0.9286，BOCPD 0.800（Precision=1.0），而一阶均值 CUSUM 降至 0.400；零变点平稳对照组（null_stationary）中 PELT/BinSeg 均仅 0.10 次误报/序列，在线 CUSUM/BOCPD 分别为 0.60 与 0.80 次/序列。

## V2 独立对抗评审整改摘要

- 修复在线 CUSUM 数据泄露：移除全局均值/标准差预标准化，改用严格因果在线递推基线估计与因果后变点评估窗口。
- 将 PELT/BinSeg 区间高斯似然代价改为中心化前缀和实现，消除大常数偏移（如 +1e6）时的灾难性相消误差。
- 用 scipy.special.gammaln 替换纯 Python math.lgamma 循环加速 BOCPD >2.3x，新增 0-CP 平稳误报对照组并修正图表运行耗时标题，经 view_file 视觉复验通过。

## 参考项目与文献

- https://arxiv.org/abs/1101.1438
- https://www.semanticscholar.org/paper/A-Cluster-Analysis-Method-for-Grouping-Means-in-the-Scott-Knott/f9fedcffd7e254ccfd2ea340dffec92f0a0cb53f
- https://arxiv.org/abs/0710.3742
- https://academic.oup.com/biomet/article-abstract/41/1-2/100/456627
- https://arxiv.org/abs/1801.00718
- https://github.com/deepcharles/ruptures
- https://centre-borelli.github.io/ruptures-docs/
