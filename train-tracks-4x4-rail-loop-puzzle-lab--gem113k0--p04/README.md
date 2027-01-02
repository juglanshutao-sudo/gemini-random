# P04 · Train Tracks 4×4 铁轨单路径行列计数谜题与唯一解验证实验室

- **项目 ID**: `train-tracks-4x4-rail-loop-puzzle-lab--gem113k0--p04`
- **所属批次**: `20270102-gem-113k0` (`gem113k0`)
- **分类**: `B` — 离散逻辑谜题与精确求解验证
- **入口文件**: `index.html`
- **迭代阶段**: `V3`（已完成）
- **独立评审数**: `1`

## 项目简介

交互式 4×4 Train Tracks（铁轨行列计数单路径）逻辑谜题与独立 Python 穷举验证器；2 道关卡（TTK-1 11 格、TTK-2 12 格）均经全路径回溯验证唯一解，前端采用哈密顿简单路径 DFS 精确判定合法连通轨迹。

## 迭代记录（V0–V3）

- **V0**: 完成批次立项登记、权威参照调研与核心规格冻结。
- **V1**: 完成核心代码实现、自动化自测/基准实验与可视化产出。
- **V2**: 1 名独立评审（A）拦截 2 项严重缺陷（Needs-Fix）：(1) PUZZLES 缺少 fixed 属性致 loadP(0) 抛出 TypeError；(2) checkTracks 用诱导子图度数判定会误拒两条自邻接合法唯一解。
- **V3**: 补齐 fixed 字段防御遍历，并将 checkTracks 升级为起点 A 到终点 B 的哈密顿简单正交路径 DFS 判定；Node VM 实测 TTK-1 与 TTK-2 加载及唯一解均返回 OK。

## 权威参照（≥3）

- [Simon Tatham's Portable Puzzle Collection — Tracks](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/tracks.html)
- [Nikoli — Numberlink & Path-Counting Logic Puzzles](https://www.nikoli.co.jp/en/puzzles/)
- [Korf, R. E. — Linear-Space Best-First & Backtracking Path Search](https://dl.acm.org/doi/10.1145/162211.162221)
