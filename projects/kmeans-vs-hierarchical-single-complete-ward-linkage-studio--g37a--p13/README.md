# K-Means++ 与层次聚类三联动对比工作室 (Single / Complete / Ward Linkage)

- **批次 / 槽位**: `20261231-g37a` / `P13`
- **类别**: `D`（探索研发：`False`，真实需求：`False`）
- **状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `web/index.html`

## 项目简介
面向各向异性拉长簇与多形状分布，实时对比 K-Means++ 与层次凝聚聚类（Single / Complete / Ward Linkage）的划分边界、树状合并过程与最优标签对齐准确率。

## 核心机制与 V2 整改亮点
实现纯 Python/JS K-Means++ 与三种凝聚联动算法；V2 修复 `clustering_accuracy` 对非 0 起始真实标签与负预测标签（如噪声簇 -1）的索引错误，并用 SciPy 匈牙利算法（`linear_sum_assignment`）替换 O(k!) 排列枚举以避免 k>8 阶乘爆炸。

## 参照项目与差距分析
- https://github.com/JustGlowing/minisom/
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy

**差距分析**：教科书示例常割裂 K-Means 与层次聚类；本工作室在同一画布与合成各向异性数据上并排展示 K-Means++ 与三种联动策略的聚类差异。

## 独立对抗评审与复验
- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **评审摘要**：R5 发现 `clustering_accuracy` 对非 0 起始标签与负数预测簇崩溃（P0）且 k>8 时 O(k!) 组合爆炸（P1）。V2 改用标签重映射 + 匈牙利算法解决并补充单测通过。
- **自动化测试**：`python3 -m unittest discover -s tests -v` 全部通过。
