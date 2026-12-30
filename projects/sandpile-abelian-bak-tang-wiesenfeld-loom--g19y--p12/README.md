# 阿贝尔沙堆 (Bak-Tang-Wiesenfeld) 自组织临界与群单位元织机

- **槽位 / 批次**: `P12` / `20261230-g19y`
- **分类**: `B` | **探索研发**: `否` | **真实需求**: `否`
- **入口**: `web/index.html`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `blocked_by_sandbox_chromium_zygote`）

## 简介

交互式 Bak-Tang-Wiesenfeld 阿贝尔沙堆模型与群单位元分形织机，支持随机落沙雪崩统计、开放边界并行松弛、阿贝尔交换律验证以及经典群单位元 e = relax(6 − relax(6)) 生成。

## 核心机制

使用向量化开放边界松弛（每步将 ≥4 的格点向四邻域各分摊 1 粒），验证任意落沙顺序下的阿贝尔交换律与周期性/不收敛上限保护。

## V2–V3 实测结果与验收结论

V2 补齐负沙粒输入拒绝与最大松弛步数防死循环守卫，Python 核心单测通过阿贝尔交换律与沙堆群单位元对称性校验，前端 JS 通过 `node --check`。

## V2 独立对抗评审整改摘要

- 新增负沙粒校验（ValueError）与 max_steps 不收敛保护（RuntimeError）。
- 验证单位元 e 满足 relax(e + e) == e 与四重对称性。

## 参考项目与文献

- https://link.aps.org/doi/10.1103/PhysRevLett.59.381
- https://pdodds.w3.uvm.edu/research/papers/others/1987/bak1987a.pdf
- https://link.aps.org/doi/10.1103/PhysRevLett.64.1613
- https://www.pnas.org/doi/10.1073/pnas.1812015116
