# StarDance 4×4 星阵区域箭头配对逻辑谜题实验室

- **项目编号**：`stardance-4x4-star-pairing-puzzle-lab--gem115n2--p04`
- **所属批次**：`20270102-gem-115n2`（Slot `P04`）
- **类别**：B. 逻辑谜题与组合验证实验室
- **阶段与状态**：`V3` · `已完成`
- **入口文件**：`index.html`
- **独立评审数**：1 名独立只读子智能体

## 项目摘要

结合每行每列每区恰一星、星间八邻域不接触与箭头方向必指星约束的 4×4 逻辑谜题实验室，关卡 SD-1 与 SD-2 均通过全排列穷举验证唯一解。

## 复现与验证

```bash
python3 verify_stardance.py
```

## 迭代记录（V0—V3）

- **V0**：完成历史 1,824 个项目零重叠查重并在 `lab/coordination` 分支完成第 115 批登记。
- **V1**：完成核心可运行实现、单元测试/自检脚本及探索项目 12 种子对照实验与基准图表生成。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：根据独立评审 A 意见：在 verify_stardance.py 中补齐 assert len(sols) == 1 唯一解断言与显式 PASS 输出，复验 SD-1（STARS=[1,7,8,14]）与 SD-2（STARS=[2,4,11,13]）均严格唯一。

## 权威参照（≥3）

- [Grandmaster Puzzles — Star Battle Rules & Variants](https://www.gmpuzzles.com/blog/star-battle-rules-and-info/)
- [Wikipedia — N-queens & Star Battle Constraint Satisfaction](https://en.wikipedia.org/wiki/Eight_queens_puzzle)
- [Knuth, D. E. (2000) — Dancing Links (Exact Cover & Constraint Puzzles)](https://arxiv.org/abs/cs/0011047)
