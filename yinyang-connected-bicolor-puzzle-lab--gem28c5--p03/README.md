# 阴阳（Yin-Yang / Shiromaru-Kuromaru）双色连通谜题与唯一解实验室

- **项目 ID**：`yinyang-connected-bicolor-puzzle-lab--gem28c5--p03`
- **所属批次**：`20261230-gem-28c5`（槽位 `P03`）
- **类别**：`B` — 经典组合逻辑谜题与唯一解验证实验室
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`index.html`

## 简介

离线交互式阴阳（Yin-Yang）4×4 双色网格逻辑谜题，实时校验黑白各自四连通性与禁止 2×2 同色方阵规则，并附独立穷举验证脚本 verify_yinyang.py 严格证明全部 2 道内置题均为唯一解（SOLUTIONS=1）。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #1 PASS：verify_yinyang.py 穷举验证两道题严格 SOLUTIONS=1，连通性与 2×2 禁则校验无误。

## 快速运行与复现

```bash
python3 verify_yinyang.py
```

## 权威参照（≥ 3 个）

- [Yin-Yang (puzzle) — Nikoli / Puzzle Wiki](https://www.janko.at/Raetsel/Yin-Yang/index.htm)
- [Connected component (graph theory) — Wikipedia](https://en.wikipedia.org/wiki/Component_(graph_theory))
- [NP-completeness of Yin-Yang puzzle — Demaine et al. (MIT)](https://arxiv.org/abs/2107.01592)
