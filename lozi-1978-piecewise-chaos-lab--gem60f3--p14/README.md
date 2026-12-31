# Lozi (1978) 分段线性混沌映射与二维奇异吸引子实验室

- **项目编号**：`lozi-1978-piecewise-chaos-lab--gem60f3--p14`（20261231-gem-60f3 · P14）
- **所属类别**：E · 经典混沌动力系统与相空间可视化实验室
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否
- **当前状态**：已完成（V3）

## 项目简介

交互式探索 René Lozi (1978) 分段线性映射 x_{n+1} = 1 - a|x_n| + y_n, y_{n+1} = b x_n，支持双参数调节、相空间吸引子高密度渲染与分岔/轨迹探针，并附带 `verify_lozi.py` 通过解析雅可比矩阵 QR 分解实证最大李雅普诺夫指数 λ₁（(1.7,0.5) +0.47079、(1.6,0.5) +0.35053、(1.8,0.4) +0.56267）。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成历史 944 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、自测/基准脚本与首轮验证。
- **V2（独立评审）**：独立评审员 A 评定 PASS：`verify_lozi.py` 精确复现经典参数 (a=1.7, b=0.5) 的正李雅普诺夫指数 λ₁ ≈ +0.4708 且三组参数轨线均有界，前端迭代与画布映射逻辑准确。
- **V3（修复复验）**：复跑 `verify_lozi.py` 确认三组参数 λ₁ 与有界半径一致，完成 V3 归档。

## 复验结果

运行 `python3 verify_lozi.py` 实测：(1.7,0.5) `λ₁=+0.47079, maxR=1.447`、(1.6,0.5) `+0.35053, 1.367`、(1.8,0.4) `+0.56267, 1.345`。

## 权威参照（≥3）

- [Lozi, R. (1978) — Un attracteur étrange (?) du type attracteur de Hénon, J. Physique Colloques 39(C5):9–10](https://hal.science/jpa-00217497)
- [Misiurewicz, M. (1980) — Strange Attractors for the Lozi Mappings, Annals of the New York Academy of Sciences 357(1):348–358](https://nyaspubs.onlinelibrary.wiley.com/doi/10.1111/j.1749-6632.1980.tb29702.x)
- [Sprott, J. C. (2003) — Chaos and Time-Series Analysis, Oxford University Press](https://sprott.physics.wisc.edu/chaos/)
