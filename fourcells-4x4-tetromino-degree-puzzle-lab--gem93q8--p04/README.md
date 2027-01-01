# Four Cells 4×4 四连格边界度数逻辑谜题与全划分枚举实验室

- **项目编号**：`fourcells-4x4-tetromino-degree-puzzle-lab--gem93q8--p04`（批次 `20270101-gem-93q8` / 槽位 `P04`）
- **类别**：`B` — 逻辑谜题与约束满足交互实验室
- **入口文件**：`index.html`
- **独立评审数**：1 名独立只读子智能体评审
- **状态**：已完成（V3 复验通过）

## 项目简介

完整枚举 4×4 棋盘全部 117 种四连格（Tetromino）连通划分，并据此生成经精确验证唯一解的 Four Cells 谜题（FC-1、FC-2 均为 SOLUTIONS=1），支持交互涂色分块与边界边数实时反馈。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史零重叠立项、权威参照调研与规格冻结。
- **V1**：完成核心源码实现、单元测试/求解器/多种子基准实验并生成实测数据。
- **V2**：完成 1 名独立子智能体逐行代码与实验评审。
- **V3**：根据 Reviewer A 建议，将 loadPuzzle(i) 初始棋盘由按行预设（意外预解 FC-1）改为全 0 空白棋盘，Node VM 回归验证通过。

## 真实权威参照

- [Nikoli Logic Puzzles: Four Cells / Five Cells Family](https://www.nikoli.co.jp/en/puzzles/)
- [OEIS A000105: Free Polyominoes Enumeration](https://oeis.org/A000105)
- [S. W. Golomb, Polyominoes: Puzzles, Patterns, Problems, and Packings (Princeton Univ. Press)](https://press.princeton.edu/books/paperback/9780691024448/polyominoes)
