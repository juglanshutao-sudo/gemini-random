# Simple Loop 4×4 哈密顿单回路逻辑谜题实验室

- **项目编号**：`simpleloop-4x4-hamiltonian-loop-puzzle-lab--gem96t2--p03`
- **所属批次**：`20270101-gem-96t2` (`gem96t2` · `P03`)
- **类别**：`B` — 经典逻辑谜题唯一解验证与交互工作室
- **入口文件**：`index.html`
- **阶段与状态**：`V3` · `已完成`
- **独立评审人数**：`1` 名

## 项目概述

4×4 Simple Loop 逻辑谜题交互实验室与穷举唯一解验证器：要求画一条单连通闭合回路精确穿过全部白格且避开黑格；内置 SL-1（14 白格）与 SL-2（12 白格）两道经 Python DFS 穷举证实严格唯一解的关卡与实时度数/单环判别器。

## V0–V3 迭代记录

- **V0**：完成全历史 1,520 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验并生成初始图表。
- **V2**：组织 3 名独立只读子智能体评审，逐行核查算法保真度、安全边界与实验统计严谨性。
- **V3**：响应独立评审 Reviewer-A（PASS_WITH_SUGGESTIONS）：清理 verify_simpleloop.py 中未使用导入与过时坐标注释并补全空白格边界保护，复验 SL-1/SL-2 均精确唯一解。

## 真实权威参照

- [Nikoli Official Puzzle Rules: Simple Loop](https://www.nikoli.co.jp/en/puzzles/)
- [PZPRV3 / Puzzle Square: Simple Loop Specification](https://puzz.link/rules.html?simpleloop)
- [MIT 6.890 Algorithmic Lower Bounds: Hamiltonian Cycles in Grid Graphs](https://courses.csail.mit.edu/6.890/)
