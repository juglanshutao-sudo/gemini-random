# 拉丁超立方采样 (LHS) vs 对偶变量/Halton QMC/粗略蒙特卡洛 4D 积分探索评测

- **项目编号**：`latin-hypercube-vs-stratified-antithetic-mc-lab--gem81d6--p13`
- **所属批次**：`20270101-gem-81d6`（槽位 `P13`，类别 `D`）
- **主入口**：`experiment.py / results.json / benchmark_plot.png`
- **独立评审数**：3
- **状态**：已完成

## 项目简介

12 种子（N=512）4D 蒙特卡洛方差缩减对照实验，官方结论「有条件成立」：在光滑可加 4D 积分（A: LHS 9.10e-05 vs Crude MC 0.044509, t=-22.45）与对称二次 4D 积分（B: LHS 3.00e-05 vs Crude MC 0.006562, t=-18.11）中 LHS 将 RMSE 降低 2–3 个数量级；但在高频振荡交互 4D 函数（C: LHS 0.011071 vs Crude MC 0.009291, t=+2.209）中边际分层失效，LHS 优势消失。

## 探索假设与失败判据

- **可证伪假设**：假设 H1–H3：在 4D 光滑可加与对称二次积分（N=512, 12 种子）上，LHS 凭借一维边际精确分层显著降低 RMSE 优于 Crude MC 与 Antithetic Variates；但在高频非线性交互振荡函数（Regime C）上，一维边际方差占比极低，LHS 的方差缩减优势将显著退化甚至消失。
- **失败判据**：若 Regime A/B 中 LHS 未显著优于 Crude MC（df=11, t_crit=2.201），或 Regime C 仍大幅领先而未出现预期退化边界，则结论须据此修正。
- **官方结论**：**有条件成立**
- **基准图表**：![Benchmark Plot](benchmark_plot.png)

## V0–V3 迭代与复验记录

- **V0**：完成立项登记、文献/需求对照与最小可运行原型骨架搭建。
- **V1**：完成核心功能、规则集或 12 种子基准实验实现与首轮自测。
- **V2**：完成 3 名独立评审员代码与实验审查。
- **V3**：Reviewer-A/B 给 PASS，Reviewer-C 指出 Regime B 中 LHS 标签 3e-05 经 .4f 四舍五入显示为 0.0000 的视觉误导 → V3 已改为 mu<1e-3 自动切换科学计数法（9.10e-05 / 3.00e-05 / 3.74e-04），重跑并视觉复检图表清晰准确。

## 权威参考资料

- [McKay, Beckman & Conover (1979) — A Comparison of Three Methods for Selecting Values of Input Variables (Technometrics)](https://www.jstor.org/stable/1268522)
- [Owen (1992) — A Central Limit Theorem for Latin Hypercube Sampling (JRSS-B)](https://academic.oup.com/jrsssb/article/54/2/541/7027988)
- [SciPy Reference — scipy.stats.qmc (LatinHypercube & Halton)](https://docs.scipy.org/doc/scipy/reference/stats.qmc.html)
