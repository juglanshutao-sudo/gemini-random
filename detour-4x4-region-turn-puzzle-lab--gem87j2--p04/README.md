# P04 — 绕行环路 (Detour 4×4) 区域转弯计数逻辑谜题实验室

- **项目 ID**: `detour-4x4-region-turn-puzzle-lab--gem87j2--p04`
- **批次**: `20270101-gem-87j2` | **分类**: `B` (组合逻辑谜题与唯一解求解实验室) | **状态**: `已完成 (V3)`
- **入口文件**: `index.html` | **独立评审**: `1 名`

## 概述

纯本地 4×4 Detour 哈密顿闭环逻辑谜题交互实验室及 Python 穷举求解器（verify_detour.py），完整枚举 4×4 网格全部 6 条哈密顿环路，内置 2 道经穷举验证唯一解的关卡（DT-1 与 DT-2 均 SOLUTIONS=1），实时统计各粗线区域内的 90° 转弯数。

## 验证与 V3 迭代记录

- **实测验证**: verify_detour.py 实测 len(ALL_CYCLES)==6，DT-1 SOLUTIONS=1，DT-2 SOLUTIONS=1。
- **V3 修复与复验**: 经独立评审运行 verify_detour.py 核验全部 6 条 4×4 哈密顿环路及 DT-1/DT-2 唯一解（Pass）。

## 参考来源

- [GMPuzzles — Detour Rules and Examples (by Thomas Snyder / Palmer Mebane)](https://www.gmpuzzles.com/blog/category/loop/detour/)
- [World Puzzle Federation (WPF) — Loop Puzzle Standards](https://gp.worldpuzzle.org/)
- [Knuth, D. E. (2011) — The Art of Computer Programming, Vol. 4A (Hamiltonian Cycles on Grid Graphs)](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
