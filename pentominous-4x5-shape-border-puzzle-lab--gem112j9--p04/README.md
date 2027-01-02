# Pentominous 4×5 五连块字母分区谜题与唯一解验证实验室

- **项目编号**：`pentominous-4x5-shape-border-puzzle-lab--gem112j9--p04`
- **所属批次**：`20270102-gem-112j9`（槽位 `P04`）
- **分类**：`B` — 逻辑谜题与组合求解实验室
- **入口文件**：`index.html`
- **当前阶段**：`V3`（已完成）
- **独立评审数**：`1`

## 项目简介

纯前端 4×5 Pentominous 交互逻辑谜题实验室，配套 Python 精确回溯验证脚本 verify_pentominous.py，内置 PM-1 与 PM-2 两道唯一解关卡（SOLUTIONS=1），支持 12 种标准五连块（F/I/L/N/P/T/U/V/W/X/Y/Z）旋转/镜像规范化判定与同型不相邻校验。

## 迭代记录（V0–V3）

- **V0**：完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**：完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**：1 名独立评审（A）给出 PASS_WITH_FIXES：确认 PM-1/PM-2 唯一解（SOLUTIONS=1）无误；指出前端 palette 直接从 PUZZLES[cur].solution 提取 4 个字母，存在泄题风险。
- **V3**：将 palette 固定为全部 12 种标准五连块字母（F/I/L/N/P/T/U/V/W/X/Y/Z），彻底消除关卡答案泄露。

## 权威参照（≥3）

- [GMPuzzles — Pentominous Rules & Examples](https://www.gmpuzzles.com/blog/pentominous-rules-and-info/)
- [Puzzle Link — Pentominous Online Interface](https://puzz.link/rules.html?pentominous)
- [Wolfram MathWorld — Pentomino](https://mathworld.wolfram.com/Pentomino.html)
