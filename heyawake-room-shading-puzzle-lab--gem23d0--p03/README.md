# Heyawake（房间涂黑）5×5 唯一解逻辑谜题实验室 (`P03`)

- **批次**：`20261230-gem-23d0` · **类别**：`B` (约束满足逻辑益智实验室) · **入口**：`index.html`
- **独立评审数**：1 · **状态**：已完成 (`V3`)

## 简介

Nikoli 经典 Heyawake 5×5 交互谜题实验室，内嵌 2 道严格矩形房间划分且经 Python 穷举验证唯一解（SOLUTIONS == 1）的题目，实时校验四项核心规则。

## 迭代与评审记录（V0–V3）

- **V2 独立评审**：独立评审 #1 对 index.html 中 2 道 5×5 题目进行独立穷举回溯验证，确认所有房间均为严格矩形且均满足 SOLUTIONS == 1（PASS）。
- **V3 修复与复验**：保留独立验证器 verify_heyawake.py 与唯一解交互校验，完成元数据与目录归档。

## 权威参照

- [Nikoli — Heyawake Official Rules](https://www.nikoli.co.jp/en/puzzles/heyawake/)
- [Wikipedia — Heyawake (NP-completeness & Rules)](https://en.wikipedia.org/wiki/Heyawake)
- [Markus Holzer & Oliver Ruepp (2007) — The Troubles of Interior Design (Heyawake NP-Complete)](https://link.springer.com/chapter/10.1007/978-3-540-72914-3_18)
