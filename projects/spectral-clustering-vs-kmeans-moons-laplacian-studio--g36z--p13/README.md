# 谱聚类 (Normalized Laplacian) vs K-Means 双月/同心圆交互对比台

- **批次与槽位**：`20261231-g36z` / `P13`
- **类别**：`D`（探索研发：`False`，真实需求：`False`）
- **当前阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **入口**：`web/index.html`

## 项目简介

纯离线 HTML5 Canvas 聚类可视化与 Python 数值内核，在双月形、同心圆与高斯团簇上同屏对比 k-NN 归一化拉普拉斯谱聚类与 K-Means++ 的分类边界、Fiedler 特征向量与最优排列聚类准确率。

## 核心机制与 V2 整改亮点

V2 在前端 JS 中以真实 k-NN 亲和矩阵 + 归一化拉普拉斯 Jacobi 特征分解 + K-Means++ 替换 V1 占位聚类逻辑，修复 Python `clustering_accuracy()` 在 k>=3 时的全排列匹配并增加 k/n_neighbors 边界校验。

## 快速运行与复验

```bash
直接用浏览器打开 web/index.html，或运行 python3 -m unittest discover -s tests
PYTHONPATH=. python3 -m unittest discover -s tests -v
```

## 参照项目与差距分析

- https://github.com/JustGlowing/minisom/
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy

**差距分析**：SciPy/NumPy 仅提供底层特征分解原语，缺乏将对称归一化拉普拉斯矩阵构造、特征嵌入与 K-Means 决策边界同屏交互对照的零依赖教学/实验工具。

## 真实需求证据

- N/A（探索/基础算法/交互类项目）

## 评审与验收摘要

- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **视觉检查**：`blocked_by_sandbox_chromium_zygote_verified_via_node_check_and_python_unittest`
- **整改结论**：R5 指出前端 JS 使用硬编码真值替代真实谱聚类、Python clustering_accuracy 在 k>=3 失效及 k/n_neighbors 越界未校验。V2 全部替换为真实算法并补全单测通过。
