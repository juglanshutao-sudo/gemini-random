# 二维水波纹干涉衍射有限差分模拟器与交互工作台

- **批次 / 槽位**：`20270101-g42c` / `P12`
- **类别**：`A`（探索研发：`False`，真实需求：`False`）
- **入口**：`web/index.html`
- **当前阶段**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

满足二维 CFL 稳定条件（c <= 1/sqrt(2)）的有限差分波动方程求解器与双点源实时干涉 HTML5 Canvas 模拟器，支持障碍壁全反射与离散波场哈密顿能量监控。

## 核心机制与 V2 实测结果

V2 修复了 R5 发现的 P0 缺陷：严格校验 0 < damping <= 1 杜绝指数发散爆炸，将 energy() 势能项修正为真实的离散空间梯度能量 0.5*c^2*sum((dx u)^2+(dy u)^2)，并复用单一离屏 Canvas 与 ImageData 消除前端每帧 60 次 GC 分配。

## 快速运行与复验

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

## 参照项目与差距分析

- https://github.com/pmiloslavsky/strange_attractor_visualizer
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy

- 本作品针对上述参照项目的体量或通用抽象，实现了轻量级、零外部重依赖、可直接单命令复现与单测验证的独立教学/工程版本，并补齐了边界防护与对抗评审回归测试。

## 真实需求证据

- 无（非真实需求安全审计配额项）
