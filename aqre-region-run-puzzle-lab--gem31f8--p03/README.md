# Aqre 区域计数与四连禁止逻辑谜题交互求解实验室

- **项目编号**：`aqre-region-run-puzzle-lab--gem31f8--p03`（Batch `20261230-gem-31f8` / `P03`）
- **类别**：`B` — 经典逻辑谜题与约束求解工作室
- **状态**：`已完成 (V3)` | **入口**：`index.html`
- **独立评审**：1 名只读独立子智能体评审

## 简介
Eric Fox 提出的 Aqre 逻辑谜题交互实验室，严格执行区域涂黑计数、黑格正交单连通（BFS）及任意行/列禁止四连黑或四连白约束，附 Python 穷举验证器证明内置双关卡均为唯一解（SOLUTIONS=1）。

## 真实验证记录
- `verify_aqre.py: Puzzle 1 & 2 SOLUTIONS=1; Node vm.Script OK`

## V0–V3 迭代日志
- V0: 设计 4x4 双关卡区域划分与线索布局，建立 Aqre 规则约束模型。
- V1: 编写 verify_aqre.py 穷举证明双关卡 SOLUTIONS=1，完成前端 BFS 连通性与四连检测。
- V2: 独立评审员 #1 交叉复核 verify_aqre.py 与 index.html 内嵌解完全一致（PASS）。
- V3: 复跑 verify_aqre.py 与 Node 校验，确认 0 阻塞缺陷。

## 权威参照
- Eric Fox, Aqre Puzzle Rules & Taxonomy (2019)
- Puzz.link Aqre Specification (https://puzz.link/rules.html?aqre)
- Nikoli / Logic Puzzle Constraint Satisfaction Literature
