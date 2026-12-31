# 迭代与对抗评审记录 — P04 (nonnegative-matrix-factorization-mu-vs-hals-vs-als-vs-pgd-bench--g36z--p04)

## 1. 参照项目（>=3 真实链接）与差距分析

- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/JustGlowing/minisom/

**差距分析**：NumPy/SciPy 未提供 NMF 求解器族，MiniSom 聚焦自组织映射；本项目在同一合成非负低秩加噪数据上量化 MU、HALS、Projected ALS 与 PGD 的纯迭代耗时与重构精度帕累托前沿。

## 2. 独立对抗评审记录（V1 → V2 整改）

- **评审配置**：3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- R1 (Methodology): 为所有求解器新增 `record_history: bool = True` 参数，计时阶段设为 `False` 彻底剔除循环内 `rel_err()` 污染，另行单独采集收敛曲线，改为 5 种子×5 重复中位数计时。
- R2 (Math/Numerical): 修复 `nmf_pgd` 在全零输入矩阵 `X=0` 时 Lipschitz 常数退化导致步长爆炸（2.2e13）的问题，增设安全下界与零矩阵直接返回保护，并补充边界单测。
- R3 (Visual/Stats): 将 Panel B 对数柱状图改为散点+IQR 误差棒；二次视觉复验发现 Panel D 中 `Projected ALS` 与 `HALS (Coord. Descent)` 标签碰撞，已调整偏移与对齐方向并重跑图表复验确认零重叠。

## 3. V2/V3 自动化测试与视觉复验结果

- **单元测试**：`python3 -m unittest discover -s tests` 全部通过（`tests_passed: true`）。
- **视觉检查**：`passed_real_png_visual_inspection`。
- **远端同步状态**：`completed_local_pending_remote_push`（当前沙箱无 GitHub PAT，完整多分支 Git 历史通过归档包与一键推送命令交付）。
