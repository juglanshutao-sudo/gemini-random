# Fillomino 多联骨牌面积划分逻辑谜题与唯一解验证实验室

- **项目 ID**：`fillomino-polyomino-size-puzzle-lab--gem29d6--p03`
- **所属批次**：`20261230-gem-29d6`（槽位 `P03`）
- **类别**：`B` — 经典组合逻辑谜题与唯一解验证实验室
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`index.html`

## 简介

离线交互式 Fillomino 4×4 经典 Nikoli 网格逻辑谜题，实时校验所有同数字四连通块面积严格等于该数字，并附独立回溯穷举验证脚本 verify_fillomino.py 证明全部 2 道内置题均为严格唯一解（SOLUTIONS=1）。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #1 PASS：verify_fillomino.py 穷举证明两道 4×4 题严格 SOLUTIONS=1 且与前端嵌入解完全一致。

## 快速运行与复现

```bash
python3 verify_fillomino.py
```

## 权威参照（≥ 3 个）

- [Fillomino — Wikipedia](https://en.wikipedia.org/wiki/Fillomino)
- [Fillomino puzzle rules — Janko.at](https://www.janko.at/Raetsel/Fillomino/index.htm)
- [Nikoli — Fillomino Official Rules](https://www.nikoli.co.jp/en/puzzles/fillomino/)
