# 水族箱（Aquarium）连通水位约束谜题与唯一解验证实验室

- **项目 ID**：`aquarium-water-level-puzzle-lab--gem28c5--p04`
- **所属批次**：`20261230-gem-28c5`（槽位 `P04`）
- **类别**：`B` — 经典组合逻辑谜题与唯一解验证实验室
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`index.html`

## 简介

离线交互式水族箱（Aquarium）4×4 逻辑谜题，严格执行同容器同水平面齐平注水与重力下沉物理约束，同步校验每行每列水量计数，并附 verify_aquarium.py 穷举证明全部 2 道题均为唯一解（SOLUTIONS=1）。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #1 PASS：verify_aquarium.py 穷举验证两道内置题严格 SOLUTIONS=1，重力与同水箱同行水位约束完全一致。

## 快速运行与复现

```bash
python3 verify_aquarium.py
```

## 权威参照（≥ 3 个）

- [Aquarium puzzle rules — Janko.at](https://www.janko.at/Raetsel/Aquarium/index.htm)
- [Aquarium (logic puzzle) — Puzzle Baron / Nikoli conventions](https://www.puzzle-aquarium.com/)
- [Constraint satisfaction problem — Wikipedia](https://en.wikipedia.org/wiki/Constraint_satisfaction_problem)
