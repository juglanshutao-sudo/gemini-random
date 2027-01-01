# Vaidyanathan (2015) 三维二次非线性混沌系统 RK4 与李雅普诺夫指数实验室

- **批次编号**：`20270102-gem-102z8`（`P14` / `gem102z8`）
- **项目目录**：`vaidyanathan-2015-chaos-lab--gem102z8--p14`
- **分类**：`A` — 视觉艺术与物理数学仿真
- **入口文件**：`index.html`
- **独立评审数**：1
- **当前阶段**：`V3`（已完成）
## 项目简介

交互式研究 Vaidyanathan (2015) 三维混沌吸引子（a=10, c=2.5，参数 b ∈ [36, 44] 扫描），实时渲染 3D 轨线、速度着色与 Benettin 最大李雅普诺夫指数估算（Python 独立核验 b=36/40/44 时 λ₁ = +1.48278 / +1.68343 / +1.92115）。

## V0–V3 迭代与独立评审修复记录

- **V0（立项与基线）**：完成全历史 1,616 项目零重叠查重与 3 份真实权威参照锚定。
- **V1（核心实现）**：实现完整可运行交付物与可复现验证脚本/自测集。
- **V2（独立评审）**：由 1 名独立只读子智能体逐行核查代码与结果。
- **V3（修复与复验）**：根据独立评审（Reviewer-A）在 Benettin 切向量重归一化中加入 max(dist, 1e-15) 防护，并将 3D 画布垂直投影缩放调整为 z * 2.8，避免 b=44 高振幅轨线顶部裁切。

## 运行与复验方式

```bash
python3 verify_vaidyanathan.py
```

## 权威参照（References）

- [Vaidyanathan, S. (2015): Analysis, Control and Synchronization of a 3-D Novel Jerk/Chaotic System (IJCM)](https://doi.org/10.1007/978-3-319-13132-0)
- [Wolf, A. et al. (1985): Determining Lyapunov Exponents from a Time Series (Physica D)](https://doi.org/10.1016/0167-2789(85)90011-9)
- [Sprott, J. C. (2010): Elegant Chaos: Algebraically Simple Chaotic Flows (World Scientific)](https://doi.org/10.1142/7183)
