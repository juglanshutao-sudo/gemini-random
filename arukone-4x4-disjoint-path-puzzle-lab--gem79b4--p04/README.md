# Arukone (满盘不相交路径) 4×4 逻辑谜题实验室

- **项目编号**: `arukone-4x4-disjoint-path-puzzle-lab--gem79b4--p04`
- **所属批次**: `20270101-gem-79b4` (`P04`, 类别 `B`)
- **探索研发**: 否 | **真实需求证据**: 否 | **独立评审数**: 1

## 项目简介
4×4 满盘 Arukone (Numberlink) 逻辑谜题实验室，支持交互填色、哈密顿简单路径校验与精确回溯求解器，预设 AK-1/AK-2 均经独立脚本验证唯一解。

## 验证与运行方式
- 入口文件: `index.html / verify_arukone.py`
- 验证命令: `python3 verify_arukone.py & Node.js VM checkArukone 哈密顿路径校验`

## V2 独立评审与 V3 修复复验
Reviewer-A 审阅结论 PASS_WITH_FIX → V3 已补齐 btnCheck 与精确哈密顿简单路径校验器 checkArukone 并细化求解状态提示。

## 权威参照
- [Nikoli — Numberlink / Arukone Rules](https://www.nikoli.co.jp/en/puzzles/numberlink/)
- [Wikipedia — Numberlink (NP-Completeness & Grid Paths)](https://en.wikipedia.org/wiki/Numberlink)
- [Janko.at — Arukone Logic Puzzles](https://www.janko.at/Raetsel/Arukone/index.htm)
