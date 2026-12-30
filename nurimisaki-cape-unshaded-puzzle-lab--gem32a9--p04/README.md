# Nurimisaki 海角白格连通逻辑谜题与唯一解验证实验室

- **项目编号**：`nurimisaki-cape-unshaded-puzzle-lab--gem32a9--p04`
- **所属批次**：`20261230-gem-32a9`（槽位 `P04`）
- **类别**：`B` — 逻辑谜题与组合算法交互实验室
- **入口文件**：`index.html`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

实现 Nikoli 风格 Nurimisaki（塗り岬）谜题交互盘面与实时校验（无 2×2 全白/全黑、圆圈与海角双射、海角直线延伸长度、白格单连通），附 verify_nurimisaki.py 证明两道 4×4 关卡均满足 SOLUTIONS=1。

## V0–V3 迭代与评审记录

- **V0**：完成零重叠立项核查、真实参照调研与 `lab/coordination` 登记。
- **V1**：完成核心源码实现与真实测试/基准验证。
- **V2 独立评审**：独立评审员 #1 复验 verify_nurimisaki.py 两关 SOLUTIONS=1，指出状态栏 2×2 错误为 1-indexed 而海角错误为 0-indexed 的 MINOR 坐标不一致。
- **V3 修复复验**：V3 统一海角错误坐标为 1-indexed (r+1, c+1)，复验 Node vm.Script 与唯一解验证器全通过。

## 权威参照

- [Nikoli — Nurimisaki Rules](https://www.nikoli.co.jp/en/puzzles/nurimisaki/)
- [Puzz.link — Nurimisaki Rules](https://puzz.link/rules.html?nurimisaki)
- [CSPuz Solver — Nurimisaki](https://github.com/semiexp/cspuz)
