# 独立对抗评审与 V0–V3 迭代日志 (P13)

- **项目**: `kmeans-vs-hierarchical-single-complete-ward-linkage-studio--g37a--p13`
- **批次**: `20261231-g37a`
- **评审覆盖**: 1 independent adversarial reviewer (R5 Interactive/Systems QA)

## 1. 参照项目与差距分析（立项 V0）
- https://github.com/JustGlowing/minisom/
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy

- **差距分析**: 教科书示例常割裂 K-Means 与层次聚类；本工作室在同一画布与合成各向异性数据上并排展示 K-Means++ 与三种联动策略的聚类差异。

## 2. 独立对抗评审发现与 V2 整改闭环
- **核心发现与修复**: R5 发现 `clustering_accuracy` 对非 0 起始标签与负数预测簇崩溃（P0）且 k>8 时 O(k!) 组合爆炸（P1）。V2 改用标签重映射 + 匈牙利算法解决并补充单测通过。
- **核心实现更新**: 实现纯 Python/JS K-Means++ 与三种凝聚联动算法；V2 修复 `clustering_accuracy` 对非 0 起始真实标签与负预测标签（如噪声簇 -1）的索引错误，并用 SciPy 匈牙利算法（`linear_sum_assignment`）替换 O(k!) 排列枚举以避免 k>8 阶乘爆炸。

## 3. V3 验收核验
- **单元测试**: `PASS`
- **视觉/运行核验**: `syntax_and_engine_verified_chromium_blocked_by_sandbox`
- **交付状态**: `completed_local_pending_remote_push`（受沙箱无 GitHub PAT 限制，完整多分支本地仓库已打包交付）
