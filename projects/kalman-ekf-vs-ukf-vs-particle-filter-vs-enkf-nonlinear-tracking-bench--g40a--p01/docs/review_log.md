# V0–V3 迭代与独立对抗评审记录 — P01 (kalman-ekf-vs-ukf-vs-particle-filter-vs-enkf-nonlinear-tracking-bench--g40a--p01)

## 1. 参照项目调研与差距分析
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

- **差距定位**: 在保持纯 Python / 标准 Web 零构建开销的前提下，补齐了参照生态中常见的边界输入防护、单线程可复现计时或离线配置规则覆盖。

## 2. 独立对抗评审记录
- **评审角色**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **发现与整改**: R1 指出 EKF/UKF 与 PF/EnKF 初始速度方差不一致及单批计时抖动；R2 发现 UKF 负中心权重 Wc[0]=-7.2011 导致新息协方差非正定风险及 r_range=0/n_ens=1 缺少校验；R3 指出 Panel D 标签拥挤与对数刻度稀疏。V2 全部整改并通过 3 项单元测试与 V2 图表真实视觉复验。

## 3. V2 复验与视觉核查结论
- **单元测试**: 100% 通过 (`PYTHONPATH=.:src python3 -m unittest discover -s tests -v`)
- **视觉/静态核查**: `passed_real_png_visual_inspection`
- **最终状态**: `V3` (`completed_local_pending_remote_push`)
