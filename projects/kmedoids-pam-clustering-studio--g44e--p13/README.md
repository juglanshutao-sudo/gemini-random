# K-Medoids (PAM) 抗离群聚类对比工作室 (PAM vs K-Means Studio)

- **批次与槽位**：`20270101-g44e` / `P13`（分类 `D`）
- **入口文件**：`web/index.html`
- **阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **视觉检查状态**：`blocked_by_sandbox_chromium_zygote`

## 项目概述

实现经典 Partitioning Around Medoids（BUILD + SWAP）聚类算法，支持 L1 曼哈顿、L2 欧氏与余弦距离及轮廓系数（Silhouette）评估，并在 HTML5 Canvas 中同屏叠加 PAM 中心点（星标）与 K-Means 质心（十字）直观展示离群点鲁棒性。

## 核心机制与 V2 整改亮点

V2 修复 `pam_cluster` 在输入包含重复坐标点导致唯一点不足或退化距离时崩溃的 P0 缺陷，并在 `web/app.js` 补齐 UI 承诺的 K-Means 对比十字标记与 PAM 五角星中心点绘制（R5 P1）。

## 实测结论与关键能力

- **算法特性**：完整实现 Kaufman & Rousseeuw PAM（BUILD 贪心初始化 + SWAP 迭代最优替换），支持 L1/L2/Cosine 距离与 Silhouette 系数评估，离群点拉扯下中心点偏移显著小于 K-Means。
- **环境说明**：沙箱内无头 Chromium 受 zygote 权限限制（`blocked_by_sandbox_chromium_zygote`），前端经 `node --check web/app.js` 校验，聚类内核经 `unittest` 全量通过。

## 真实参照项目与差距分析

- **[scikit-learn-extra `KMedoids`](https://github.com/scikit-learn-contrib/scikit-learn-extra)**：Python 生态常用 PAM 实现；本项目以零依赖纯 Python + Canvas 复现 BUILD/SWAP 全过程并支持交互注入离群点。
- **[scikit-learn `KMeans` & `silhouette_score`](https://github.com/scikit-learn/scikit-learn)**：经典聚类基准；本项目同屏叠加 K-Means 质心偏移，直观对比 PAM 在离群点干扰下的稳定性。
- **[SciPy `spatial.distance`](https://github.com/scipy/scipy)**：距离矩阵工具集；本项目原生支持 L1/L2/Cosine 三种度量并安全处理重复点。

## 快速运行与复验

```bash
# 运行自动化单元测试
python3 -m unittest discover -s tests -v
```
