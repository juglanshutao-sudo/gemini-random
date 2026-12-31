# Heyablock 4×4 房间涂黑连通谜题与唯一解验证实验室

- **项目编号**: `heyablock-4x4-room-shade-puzzle-lab--gem68q2--p04`（批次 `20261231-gem-68q2` · 槽位 `P04`）
- **类别**: B · 逻辑谜题、唯一解验证与数据结构算法引擎
- **入口文件**: `index.html`
- **探索研发**: 否
- **真实需求证据**: 否
- **独立评审人数**: 1 名（真实独立子智能体代码与数据核验）

## 项目简介

交互式 Heyablock 4×4 房间涂黑逻辑谜题网页应用与独立 Python 位掩码穷举验证器，实时校验房间数字提示、同房间黑格四连通、异房间黑格不共边与白格全局连通四大约束，内置 HB-1/HB-2 两道唯一解（SOLUTIONS=1）关卡。

## V0–V3 迭代与评审记录

- **V0**: 完成历史 1,072 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**: 完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**: 独立评审员 A 评 PASS：核验 verify_heyablock.py 对 HB-1 与 HB-2 的全空间穷举唯一解（SOLUTIONS=1）及前端四项规则检测无误。
- **V3**: 复跑 verify_heyablock.py 确认 HB-1 与 HB-2 保持 SOLUTIONS=1，完善项目说明与元数据。

## 权威参考资料

- [Puzz.link — Heyablock Puzzle Rules](https://puzz.link/rules.html?heyablock)
- [Nikoli — Heyawake Family Logic Puzzles](https://www.nikoli.co.jp/en/puzzles/heyawake/)
- [Holzer, M. & Ruepp, O. (2007) — The Troubles of Interior Design: A Complexity Analysis of the Game Heyawake, FUN 2007](https://doi.org/10.1007/978-3-540-72914-3_18)
