# Pencils 4×4 铅笔笔尖-笔身面积约束逻辑谜题与唯一解实验室

- **项目 ID**：`pencils-4x4-tip-body-puzzle-lab--gem94r9--p04`
- **批次**：`20270101-gem-94r9`（槽位 `P04` / 分类 `B - 组合逻辑谜题与约束满足唯一解实验室`）
- **入口文件**：`index.html`
- **独立评审数**：1 名

## 项目简介

实现 Pencils 逻辑谜题规则（将 4×4 网格划分为若干由矩形笔身与同长直线笔芯组成的铅笔，笔尖紧贴笔身且每支笔身最多包含 1 个指示面积的数字提示），配套 verify_pencils.py 验证 PC-1 / PC-2 均严格唯一解（SOLUTIONS=1）。

## V3 评审修复与复验记录

响应 Reviewer-A 评审修复：前端校验补齐单支笔身最多包含 1 个数字提示（bodyNumCount <= 1）以与 Python 验证器完全一致，并修正 verify_pencils.py 过期注释后复测 PASS。

## 权威参照

- [puzz.link Pencils Puzzle Rules](https://puzz.link/rules.html?pencils)
- [Grandmaster Puzzles: Pencils Genre Overview](https://www.gmpuzzles.com/blog/)
- [Donald E. Knuth, Dancing Links (Exact Cover Algorithms)](https://arxiv.org/abs/cs/0011047)
