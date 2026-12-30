# Takuzu / Binairo 0-1 二进制逻辑谜题与约束检测实验室

- **项目编号**：`takuzu-binairo-binary-puzzle-lab--gem20a7--p04`（Batch `20261230-gem-20a7` / `P04`）
- **类别**：`B` — 逻辑谜题与组合求解
- **入口文件**：`index.html`
- **当前状态**：`已完成`（`V3`）

## 简介

交互式 Takuzu（Binairo）6×6 二进制逻辑谜题工具，实时检查三连同值违规、行列 0/1 数量失衡与重复行/列冲突，内置 2 套 8 线索谜题均经独立穷举回溯验证严格唯一解。

## 迭代记录（V0–V3）

- **V0**：完成历史 304 项目程序化零重叠查重并在 `lab/coordination` 登记立项。
- **V1**：完成核心功能实现、单元测试 / 数值验证脚本与首轮基准图表生成。
- **V2**：独立评审 #1 独立编写 Python 穷举回溯验证器核验 2 套 6×6 谜题：Puzzle 0 与 Puzzle 1 均严格满足 SOLUTIONS == 1 且与内置答案完全一致，前端冲突检测逻辑与 Node 语法校验全部 PASS。
- **V3**：保留经独立穷举验证的唯一解关卡与三类约束实时高亮，完成归档。

## 参考资料

- [Takuzu / Binairo — Rules & NP-Completeness](https://en.wikipedia.org/wiki/Takuzu)
- [Simon Tatham's Portable Puzzle Collection — Unruly](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/unruly.html)
- [De Biasi (2012) — Binary Puzzle is NP-complete](https://arxiv.org/abs/1203.0217)
