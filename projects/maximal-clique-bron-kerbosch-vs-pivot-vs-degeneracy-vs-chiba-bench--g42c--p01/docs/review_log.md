# 独立对抗评审与 V0–V3 迭代日志 (20270101-g42c / P01)

- **评审覆盖**：3 independent reviewers (R1 Methodology, R2 Math/Edge-Cases, R3 Visual/Stats)
- **视觉检查状态**：`passed_real_png_visual_inspection`
- **自动化测试状态**：`tests_passed = true`

## 参照项目与差距分析

- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

## 评审发现与 V2 整改闭环

R1 指出 V1 中 BK Naive/Tomita 每层递归冗余分配 R|{v} 且 clustered 记录硬编码 density=0.0；R2 复现自环输入触发 RecursionError/IndexError/静默 0 团，且 make_clustered_graph(k=0) 除零；R3 指出 Panel D 标签重叠与红绿配色问题。V2 全部修复并补齐自环/空图/完全图/非法参数单测，V2 四联图经真实视觉复验零重叠。

## V0–V3 里程碑记录

1. **V0**：在 `lab/coordination` 分支登记槽位 `P01` 并核对历史 640 个既有项目目录零重复。
2. **V1**：完成核心源码、测试套件（及基准实验/交互界面/CLI），全部通过自动化验证。
3. **V2**：依据独立对抗评审意见完成 P0/P1/P2 缺陷整改、补充回归测试并完成基准复跑与图表真实视觉复验。
4. **V3**：补齐 `project.json`、`README.md` 与 `docs/review_log.md`，合并至 `main` 并重建全量作品目录。
