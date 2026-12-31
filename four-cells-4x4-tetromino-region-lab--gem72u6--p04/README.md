# Four Cells (4×4 四格连通区域划分) 逻辑谜题实验室

- **批次 / 槽位**：`20261231-gem-72u6` / `P04`
- **分类**：B · 组合逻辑谜题与唯一解求解器实验室
- **状态**：已完成（`V3`）
- **独立评审数**：1 名
- **入口文件**：`index.html`

## 项目简介

4×4 棋盘四格骨牌（Tetromino）区域划分谜题与回溯唯一解验证器：每个连通区域恰好 4 格、数字格表示该格周边归属本区域的边数；内置 FC-1/FC-2 两道严格唯一解（SOLUTIONS=1）关卡。

## 实测验证结果

python3 verify_four_cells.py 实测 FC-1、FC-2 均为 SOLUTIONS=1。

## 独立评审与 V3 修复记录

- **V2 独立评审**：独立评审员 A 评 PASS（通过）：核验区域连通性、4 格大小与边计数规则，确认 FC-1/FC-2 均为唯一解（SOLUTIONS=1）。
- **V3 修复与复验**：保留 V1 稳定核心，完成元数据、README 与目录归档复核。

## 参考资料

- [Otto Janko — Four Cells (Vier Zellen) Rules](https://www.janko.at/Raetsel/Four-Cells/index.htm)
- [Golomb, S. W. — Polyominoes: Puzzles, Patterns, Problems, and Packings](https://press.princeton.edu/books/paperback/9780691024448/polyominoes)
- [Wikipedia — Tetromino](https://en.wikipedia.org/wiki/Tetromino)
