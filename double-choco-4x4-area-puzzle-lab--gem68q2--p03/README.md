# Double Choco 4×4 双色全等区域分割谜题与唯一解验证实验室

- **项目编号**: `double-choco-4x4-area-puzzle-lab--gem68q2--p03`（批次 `20261231-gem-68q2` · 槽位 `P03`）
- **类别**: B · 逻辑谜题、唯一解验证与数据结构算法引擎
- **入口文件**: `index.html`
- **探索研发**: 否
- **真实需求证据**: 否
- **独立评审人数**: 1 名（真实独立子智能体代码与数据核验）

## 项目简介

交互式 Double Choco（Nikoli 双色巧克力）4×4 区域分割谜题网页应用与独立 Python 精确穷举验证器，支持双色（白/灰）面积相等、同构/旋转/翻转全等校验与数字线索实时反馈，内置 2 道经验证唯一解（SOLUTIONS=1）谜题。

## V0–V3 迭代与评审记录

- **V0**: 完成历史 1,072 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**: 完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**: 独立评审员 A 评 PASS：核验 verify_double_choco.py 对 DC-1（REGIONS=[4,4,6,2]）与 DC-2（REGIONS=[6,2,6,2]）的穷举唯一解（SOLUTIONS=1）及前端全等判定逻辑完全一致。
- **V3**: 复跑 verify_double_choco.py 确认 DC-1 与 DC-2 均保持 SOLUTIONS=1，补齐文档与元数据。

## 权威参考资料

- [Nikoli — Double Choco Official Rules](https://www.nikoli.co.jp/en/puzzles/double_choco/)
- [Puzz.link — Double Choco Interactive Player & Rules](https://puzz.link/rules.html?dbchoco)
- [Knuth, D. E. (2020) — TAOCP Vol. 4B: Combinatorial Algorithms (Exact Cover & Polyomino Partitioning)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
