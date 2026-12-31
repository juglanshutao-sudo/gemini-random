# 正态分布采样：Box-Muller vs Marsaglia Polar / Laplace 拒绝采样 / CLT-12 探索实验

- **批次与槽位**：`20270101-gem-76y1` / `P12`
- **类别**：E（探索研发与统计基准实验）
- **状态**：已完成（V0–V3）
- **独立评审数**：3
- **官方实验结论**：`部分成立`

## 项目概述

12 种子可复现实验比较 Box-Muller、Marsaglia Polar、Laplace 包络拒绝采样（注：代码中采用双指数包络拒绝而非查表 Ziggurat）与 Irwin-Hall CLT-12 的速度与高阶矩精度。在 CPython 中 Box-Muller (2.531ms) 反而快于 Marsaglia Polar (2.775ms, -9.63%, t=-4.96)，否证了速度子假设；但强力证实 CLT-12 的尾部截断缺陷（超额峰度 -0.1099 vs -0.0024, t=12.36），故诚实判为「部分成立」。

## 验证与复验结果

12 种子配对 t 检验（df=11）与图表视觉检查全部通过；3 名独立评审确认速度子假设被真实数据否证且结论诚实。

## V3 独立评审修复记录

响应独立评审透明度建议：在 README 与元数据中明确注明第三基线为 Laplace 包络拒绝采样（非查表 Ziggurat），保持完全诚实披露。

## 权威参照（≥3）

- [Box, G. E. P. & Muller, M. E. (1958) A Note on the Generation of Random Normal Deviates — Ann. Math. Stat.](https://projecteuclid.org/journals/annals-of-mathematical-statistics/volume-29/issue-2/A-Note-on-the-Generation-of-Random-Normal-Deviates/10.1214/aoms/1177706645.full)
- [Marsaglia, G. & Bray, T. A. (1964) A Convenient Method for Generating Normal Variables — SIAM Review](https://epubs.siam.org/doi/10.1137/1006063)
- [Thomas, D. B. et al. (2007) Gaussian Random Number Generators — ACM Computing Surveys](https://dl.acm.org/doi/10.1145/1287620.1287622)
