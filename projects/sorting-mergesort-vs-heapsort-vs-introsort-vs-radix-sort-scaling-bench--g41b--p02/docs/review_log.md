# P02 独立对抗评审与 V0–V3 迭代日志

- **项目**: `sorting-mergesort-vs-heapsort-vs-introsort-vs-radix-sort-scaling-bench--g41b--p02`
- **批次**: `20270101-g41b`
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)

## 1. 参照项目与差距分析
- https://github.com/numpy/numpy
- https://github.com/scipy/scipy
- https://github.com/grantjenks/python-sortedcontainers

- **差距分析**: 参照上述成熟开源实现与安全公告，本作品在 V0–V1 阶段优先完成零外部服务依赖的最小完整可运行版本，在 V2 阶段根据独立评审逐项补齐算法公平性、数值稳定性、边界校验、安全解析防绕过与图表/交互精度差距。

## 2. 独立对抗评审发现与 V2 整改复验
R1 指出 mergesort 回拷开销、introsort 元组排序选轴与切片拷贝、20 位键宽偏袒基数排序；R2 复现 np.int64 宽跨度溢出与 base_bits<=0 未校验；R3 指出 Panel B 图例遮挡柱体与 Panel D Heapsort 标签被 Mergesort 圆点遮挡。V2 全部修复并重绘复验。

## 3. V3 验收结论
- 核心功能与回归单元测试：`PASS`
- 视觉/语法复验：`passed_real_png_visual_inspection`
- 交付状态：`completed_local_pending_remote_push`（受沙盒无 GitHub PAT 限制，已完整提交本地多分支 Git 历史并打包归档）
