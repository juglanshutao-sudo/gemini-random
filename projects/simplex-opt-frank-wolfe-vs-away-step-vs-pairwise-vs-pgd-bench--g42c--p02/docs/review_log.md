# 独立对抗评审与 V0–V3 迭代日志 (20270101-g42c / P02)

- **评审覆盖**：3 independent reviewers (R1 Methodology, R2 Math/Edge-Cases, R3 Visual/Stats)
- **视觉检查状态**：`passed_real_png_visual_inspection`
- **自动化测试状态**：`tests_passed = true`

## 参照项目与差距分析

- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

## 评审发现与 V2 整改闭环

R1 发现 PGD 计时区包含 np.linalg.norm(Q,2) SVD、起点不对称及 500 步截断；R2 发现 Pairwise FW 缺少重归一化、project_simplex 空数组越界及 1D 负零 gap；R3 指出 Panel A 图例遮挡与 kappa 字面量。V2 全部修复并提高上限至 1500 步、重跑基准并通过 V2 图表真实视觉复验。

## V0–V3 里程碑记录

1. **V0**：在 `lab/coordination` 分支登记槽位 `P02` 并核对历史 640 个既有项目目录零重复。
2. **V1**：完成核心源码、测试套件（及基准实验/交互界面/CLI），全部通过自动化验证。
3. **V2**：依据独立对抗评审意见完成 P0/P1/P2 缺陷整改、补充回归测试并完成基准复跑与图表真实视觉复验。
4. **V3**：补齐 `project.json`、`README.md` 与 `docs/review_log.md`，合并至 `main` 并重建全量作品目录。
