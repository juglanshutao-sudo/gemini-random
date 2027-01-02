# Shingoki 黑白珍珠单回路约束求解与互动谜题工作室

- **批次 / 槽位**: `20261231-g37a` / `P11`
- **类别**: `B`（探索研发：`False`，真实需求：`False`）
- **状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `web/index.html`

## 项目简介
实现经典 Nikoli Shingoki（白珠直穿、黑珠直角转弯且两侧直线段长度之和等于数字）单回路约束满足求解器、解验证器与可点击画线的 HTML5 Canvas 交互谜题界面。

## 核心机制与 V2 整改亮点
基于回溯剪枝与连通单回路校验实现完整 CSP 求解器；V2 修复 verify_solution 对重复反向边 (u,v)/(v,u) 的漏检缺陷，规范化无向边键与 straight_len 计算，并增加非法珠子颜色与越界坐标校验。

## 参照项目与差距分析
- https://github.com/robx/pzprjs
- https://github.com/sabo2/pzprjs
- https://github.com/numpy/numpy

**差距分析**：传统网页谜题播放器侧重手动游玩而缺少独立可嵌入的 Python CSP 求解/验证核；本作品同时提供严谨后端求解验证与零依赖前端交互板。

## 独立对抗评审与复验
- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **评审摘要**：R5 发现重复反向边绕过 verify_solution 校验（P0）及 straight_len 未归一化、未拒绝非法珠子颜色。V2 全面修复并新增回归单测验证通过。
- **自动化测试**：`python3 -m unittest discover -s tests -v` 全部通过。
