# 独立对抗评审与 V0–V3 迭代日志 (20270101-g42c / P03)

- **评审覆盖**：3 independent reviewers (R1 Methodology, R2 Math/Edge-Cases, R3 Visual/Stats)
- **视觉检查状态**：`passed_real_png_visual_inspection`
- **自动化测试状态**：`tests_passed = true`

## 参照项目与差距分析

- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/grantjenks/python-sortedcontainers

## 评审发现与 V2 整改闭环

R1 与 R3 共同指出 V1 使用 C 语言 heapq 导致 O(n log k) 在 k=N/2 仍反超纯 Python O(n) 的跨层偏差，以及 Panel A/D 图例与标签重叠、Panel B 线性横轴拥挤；R2 指出 k=True 被静默接受。V2 切换为同层纯 Python 二叉堆并修复所有视觉与校验问题，真实交叉清晰呈现。

## V0–V3 里程碑记录

1. **V0**：在 `lab/coordination` 分支登记槽位 `P03` 并核对历史 640 个既有项目目录零重复。
2. **V1**：完成核心源码、测试套件（及基准实验/交互界面/CLI），全部通过自动化验证。
3. **V2**：依据独立对抗评审意见完成 P0/P1/P2 缺陷整改、补充回归测试并完成基准复跑与图表真实视觉复验。
4. **V3**：补齐 `project.json`、`README.md` 与 `docs/review_log.md`，合并至 `main` 并重建全量作品目录。
