# Creek 顶点涂黑与白格单连通逻辑谜题实验室

- **项目编号**：`creek-vertex-shaded-puzzle-lab--gem31f8--p04`（Batch `20261230-gem-31f8` / `P04`）
- **类别**：`B` — 经典逻辑谜题与约束求解工作室
- **状态**：`已完成 (V3)` | **入口**：`index.html`
- **独立评审**：1 名只读独立子智能体评审

## 简介
Nikoli 经典 Creek（小溪）谜题交互工作室，精确校验格点 0–4 周围涂黑数约束及所有未涂黑格（小溪）正交单连通约束，附 verify_creek.py 穷举证明内置双关卡均为唯一解（SOLUTIONS=1）。

## 真实验证记录
- `verify_creek.py: Puzzle 1 & 2 SOLUTIONS=1; Node vm.Script OK`

## V0–V3 迭代日志
- V0: 建立 Creek 顶点计数与白格单连通约束规范并设计双关卡。
- V1: 编写 verify_creek.py 证明双关卡 SOLUTIONS=1，实现前端交互棋盘与实时规则诊断。
- V2: 独立评审员 #1 复核顶点边界裁剪与白格 BFS 连通逻辑完全正确（PASS）。
- V3: 复跑 verify_creek.py 与 Node 校验确认零缺陷交付。

## 权威参照
- Nikoli Puzzle Communication: Creek (クリーク) Official Rules
- Puzz.link Creek Specification (https://puzz.link/rules.html?creek)
- T. Yato & T. Seta, Complexity and Completeness of Finding Another Solution (IEICE 2003)
