# P16 · van Emde Boas (vEB) 树 O(log log U) 整数前驱后继引擎

- **项目 ID**：`veb-van-emde-boas-tree-engine--gem71t5--p16`
- **所属批次**：`20261231-gem-71t5`（阶段 `V3 已完成`）
- **类别**：E · 经典高级数据结构与算法引擎
- **入口文件**：`veb_tree.py`
- **独立评审数**：1

## 项目简介

遵循 CLRS 第 20 章规范实现的懒分配 van Emde Boas 树（U=2^k），支持 O(log log U) 整数插入、删除、成员判定、前驱与后继查询；内置 5,000 步随机差分模糊测试（对比标准集合精确一致）、u=2 越界查询测试与 3 万次操作基准（45.80 ms）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 1,120 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心功能、自测脚本或多基线实验实现与首轮验证。
- **V2**：独立评审员 A 评 PASS_WITH_FIXES：指出 u==2 基本情形下 successor(x) 对 x<0 返回 None、predecessor(x) 对 x>1 返回 None 的边界缺陷，并存在未使用的 import math。
- **V3**：将 x < self.min / x > self.max 判断前置到 u==2 分支之前、移除未使用 import math 并在 self_test() 新增 u=2 越界断言；5,000 步模糊测试与边界回归全部通过。

## 权威参照

- [van Emde Boas, P. (1975) — Preserving Order in a Forest in Less Than Logarithmic Time, Proc. 16th IEEE FOCS, 75–84](https://doi.org/10.1109/SFCS.1975.26)
- [Cormen, T. H. et al. (2022) — Introduction to Algorithms (4th ed.), Ch. 20 van Emde Boas Trees, MIT Press](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
- [Erik Demaine — MIT 6.851 Advanced Data Structures Lecture 11: Integer Data Structures (vEB Trees)](https://courses.csail.mit.edu/6.851/spring12/lectures/L11.html)
