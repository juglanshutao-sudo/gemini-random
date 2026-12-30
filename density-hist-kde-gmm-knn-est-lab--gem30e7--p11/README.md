# 一维密度估计（Histogram / KDE / EM-GMM-3 / kNN）单峰与三峰 12 种子实证研究

- **项目编号**: `density-hist-kde-gmm-knn-est-lab--gem30e7--p11`
- **所属批次**: `20261230-gem-30e7` (`P11`)
- **类别**: `E` — 探索性多基线 12 种子科学实验研究
- **入口文件**: `experiment.py`
- **探索研发项目**: `是 (3 名独立评审)`
- **真实需求证据**: `否`
- **官方实验结论**: `部分成立`

## 简介

探索性 12 种子（3001–3012）一维概率密度估计对比研究，在单峰高斯 N(0,1) 与三峰偏态混合分布两种制度下，以数值积分平方误差（ISE）与留出对数似然（LL）严格对比 Sturges 直方图、Silverman 高斯 KDE、3-restart EM-GMM-3 与归一化 kNN 密度估计。

## 迭代与独立评审复验（V0–V3）

- **V0**: 零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**: 实现核心程序与验证脚本/基准测试并完成首轮运行验证。
- **V2**: 组织 3 名独立只读子智能体执行代码、安全性与方法学审计。
- **V3**: 3 名独立评审均指出 V1 中 kNN 密度未在支撑区间归一化导致测试对数似然异常超过 N(0,1) 理论熵上限（-1.4189）：V3 已在 X_GRID 上严格归一化 kNN PDF（积分=1.0000）并为 EM-GMM-3 增加 3 次随机重启。复验结果：单峰 KDE 最优（ISE 0.0027 vs GMM 0.0040 / Hist 0.0091 / kNN 0.0178，kNN LL 回归合理值 -1.4841）；三峰中 Silverman 带宽过平滑（ISE 0.0288）败给 EM-GMM-3（0.0059）、kNN（0.0146）与直方图（0.0250），诚实结论：部分成立。

## 权威参考资料

- [Silverman, B. W. (1986). Density Estimation for Statistics and Data Analysis. Chapman & Hall.](https://doi.org/10.1201/9781315140919)
- [Dempster, A. P., Laird, N. M., & Rubin, D. B. (1977). Maximum Likelihood from Incomplete Data via the EM Algorithm. JRSS-B.](https://doi.org/10.1111/j.2517-6161.1977.tb01600.x)
- [Loftsgaarden, D. O. & Quesenberry, C. P. (1965). A Nonparametric Estimate of a Multivariate Density Function. Ann. Math. Stat.](https://doi.org/10.1214/aoms/1177700079)
