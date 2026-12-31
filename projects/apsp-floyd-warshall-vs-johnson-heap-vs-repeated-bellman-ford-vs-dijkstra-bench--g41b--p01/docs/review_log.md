# P01 独立对抗评审与 V0–V3 迭代日志

- **项目**: `apsp-floyd-warshall-vs-johnson-heap-vs-repeated-bellman-ford-vs-dijkstra-bench--g41b--p01`
- **批次**: `20270101-g41b`
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)

## 1. 参照项目与差距分析
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/python-control/Slycot

- **差距分析**: 参照上述成熟开源实现与安全公告，本作品在 V0–V1 阶段优先完成零外部服务依赖的最小完整可运行版本，在 V2 阶段根据独立评审逐项补齐算法公平性、数值稳定性、边界校验、安全解析防绕过与图表/交互精度差距。

## 2. 独立对抗评审发现与 V2 整改复验
R1 指出 V1 中 Floyd-Warshall 用 NumPy 向量化而其余三法用纯 Python 导致稀疏图渐近交叉倒挂、环境变量晚于 numpy 导入、未测负权场景；R2 复现出 johnson_apsp 在 -5e-10 负环上因容差不一致死循环；R3 指出对数刻度偏疏。V2 全部修复并补齐微小负环/断连/平行边单测，V2 四联图经真实视觉复验通过。

## 3. V3 验收结论
- 核心功能与回归单元测试：`PASS`
- 视觉/语法复验：`passed_real_png_visual_inspection`
- 交付状态：`completed_local_pending_remote_push`（受沙盒无 GitHub PAT 限制，已完整提交本地多分支 Git 历史并打包归档）
