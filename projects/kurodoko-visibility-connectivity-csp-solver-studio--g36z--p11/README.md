# Kurodoko（黑哪儿）可见性与连通性 CSP 求解实验室

- **批次与槽位**：`20261231-g36z` / `P11`
- **类别**：`B`（探索研发：`False`，真实需求：`False`）
- **当前阶段与状态**：`V3` / `completed_local_pending_remote_push`
- **入口**：`web/index.html`

## 项目简介

纯离线 HTML5 Canvas 交互棋盘与 Python 约束传播+回溯 CSP 求解器，内置多关卡 Kurodoko 谜题，实时校验黑格不相邻、白格全局正交连通与数字格十字可见白格计数三条核心约束。

## 核心机制与 V2 整改亮点

V2 修复 `verify_solution()` 接受非法格子值与尺寸不匹配棋盘的 P0 缺陷，新增数字线索 `<= 0` 或越界坐标校验，强化 CSP 求解与解校验的严格数学完备性。

## 快速运行与复验

```bash
直接用浏览器打开 web/index.html，或运行 python3 -m unittest discover -s tests
PYTHONPATH=. python3 -m unittest discover -s tests -v
```

## 参照项目与差距分析

- https://github.com/robx/pzprjs
- https://github.com/sabo2/pzprjs
- https://github.com/numpy/numpy

**差距分析**：pzprjs 侧重前端人工游玩与判对，未附带轻量透明的 Python 约束传播+BFS 连通性剪枝求解引擎；本项目将交互盘面与可审计 CSP 求解器一体化交付。

## 真实需求证据

- N/A（探索/基础算法/交互类项目）

## 评审与验收摘要

- **评审覆盖**：1 independent adversarial reviewer (R5 Interactive/Systems QA)
- **视觉检查**：`blocked_by_sandbox_chromium_zygote_verified_via_node_check_and_python_unittest`
- **整改结论**：R5 指出 verify_solution() 接受非 {0,1} 非法值与尺寸不匹配棋盘，且缺少 <=0 线索校验。V2 全部修复并补充边界单测通过。
