# 骑士巡逻 Warnsdorff + Pohl 前瞻与闭合巡逻剪枝交互工作室

- **批次 / 槽位**：`20270101-g45f` / `P12`
- **分类**：`B`（探索研发：`False`，真实需求：`False`）
- **入口**：`web/index.html`
- **状态**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

支持任意 n≥5 开放巡逻与偶数阶闭合哈密顿巡逻的骑士巡逻求解引擎与 Canvas 可视化工作室，结合 Warnsdorff 最小出度启发式、欧氏中心距/二级出度和多模式打破平局与终点可达性剪枝。

## 核心机制与 V2 整改结论

V2 彻底修复 R5 发现的两项 P0 缺陷：（1）Python 闭合巡逻引擎引入三模式打破平局（欧氏平方中心距、起点邻接惩罚、Pohl 二级出度和），使 n=6, 8, 10, 12 全部在 0.37s 内求得合法闭合巡逻；（2）前端 JS 移植带死路剪枝与节点上限的回溯 Warnsdorff，彻底解决 N=11 贪心卡死在 113/121 格的问题。

## 真实参照项目与差距分析

- https://github.com/TheAlgorithms/Python
- https://github.com/networkx/networkx
- https://github.com/google/or-tools

**差距分析**：多数教学实现仅提供单遍贪心 Warnsdorff（在 N=11 或闭合约束下极易失败）；本项目通过多模式打破平局+回溯剪枝在纯 Python/JS 下稳定覆盖开放与闭合全场景。

## 独立对抗评审与验收

- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive Studios & Systems QA)
- **评审与整改摘要**：R5 实测发现 JS 贪心在 N=11 仅走 113/121 格（P0）及 Python 闭合巡逻在 n=10,12 返回 None（P0）。V2 全部修复并新增 n=11 开放与 n=6,8,10,12 闭合巡逻自动化验证。
- **视觉验证状态**：`blocked_by_sandbox_chromium_zygote`
- **自动化测试**：`python3 -m unittest discover -s tests` 全部通过。
