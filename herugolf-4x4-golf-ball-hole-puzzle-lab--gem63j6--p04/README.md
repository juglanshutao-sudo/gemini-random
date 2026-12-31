# Herugolf 4×4 高尔夫递减推杆路径逻辑谜题实验室

- **项目 ID**：`herugolf-4x4-golf-ball-hole-puzzle-lab--gem63j6--p04`
- **所属批次**：`20261231-gem-63j6`（槽位 `P04`）
- **类别**：B · 逻辑谜题与唯一解约束求解实验室
- **入口文件**：`index.html`
- **独立评审人数**：1

## 项目简介

交互式 4×4 Nikoli Herugolf 逻辑谜题与穷举验证器 verify_herugolf.py。每颗数字球按 n, n−1, …, 1 逐杆正交推击入洞，轨迹不可交叉、不可落水且满足池塘越障规则。内置两道关卡 HG-1 与 HG-2 均经完备搜索验证存在唯一解（SOLUTIONS=1），前端 validatePaths 与 Python 校验器一致。

## V0–V3 迭代与评审记录

- **V0**：完成历史 992 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证与首轮自检。
- **V2**：独立评审员 A 评 APPROVE：核验 verify_herugolf.py 中 HG-1 与 HG-2 严格唯一解（SOLUTIONS=1），前端递减步长与落点合法性校验无误。
- **V3**：完成元数据标准化与合规校验。

## 参考资料

- [Nikoli — Herugolf Official Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/herugolf/)
- [Puzz.link — Herugolf Rules & Interactive Reference](https://puzz.link/rules.html?herugolf)
- [Russell & Norvig (2020) — Artificial Intelligence: A Modern Approach (4th ed.), CSP Search](https://aima.cs.berkeley.edu/)
