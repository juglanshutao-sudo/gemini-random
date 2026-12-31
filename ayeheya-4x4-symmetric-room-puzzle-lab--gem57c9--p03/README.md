# Ayeheya 4×4 房间对称涂黑逻辑谜题与唯一解验证实验室

- **项目编号**：`ayeheya-4x4-symmetric-room-puzzle-lab--gem57c9--p03`（批次 `20261231-gem-57c9` · 槽位 `P03`）
- **分类**：B · 零依赖纯前端逻辑谜题与穷举唯一解实验室
- **阶段与状态**：`V3` · 已完成
- **独立评审**：1 名独立只读子智能体评审完成

## 简介

纯前端 4×4 Ayeheya（Ekawayeh）逻辑谜题实验室，严格执行房间内黑格 180° 点对称、数字计数、黑格不相邻、白格全连通及白格不跨越双边界线规则，内置 2¹⁶ 全空间穷举求解器并保证两套关卡（L1-Symmetric-Cross、L4-Pinwheel-Frame）均为唯一解。

## 核心说明与复现

- 规则要点：每个房间内黑格满足 180° 点对称且计数匹配提示数字；黑格正交不相邻；全部白格正交连通；连续直线白格不得跨越超过一条房间边界。
- 唯一解验证：内置 `2^16 = 65,536` 全状态穷举器，实测 `L1-Symmetric-Cross`（`sols=1`）与 `L4-Pinwheel-Frame`（`sols=1`）。

## 迭代记录（V0 → V3）

- **V0**：完成历史 896 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现与首轮实测验证。
- **V2**：完成 1 名独立只读评审员审阅。
- **V3**：采纳独立评审员 A 建议：将界面按钮与提示文案统一由“回溯求解”修正为准确的“穷举求解”，并将唯一解/多解后缀改为按 `sols.length === 1` 动态判定，完成 JS 语法复验。

## 参考资料

- [Nikoli — Ayeheya (Heyawake Variant) Puzzle Rules](https://www.nikoli.co.jp/en/puzzles/heyawake/)
- [Puzz.link — Ayeheya Rules & Interactive Spec](https://puzz.link/rules.html?ayeheya)
- [Holzer, M. & Ruepp, O. (2007) — The Troubles of Interior Design: A Complexity Analysis of the Game Heyawake, FUN 2007](https://doi.org/10.1007/978-3-540-72914-3_18)
