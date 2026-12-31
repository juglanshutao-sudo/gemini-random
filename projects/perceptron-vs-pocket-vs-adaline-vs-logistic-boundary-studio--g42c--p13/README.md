# 线性分类四算法决策边界交互实验室 (Perceptron vs Pocket vs Adaline vs Logistic)

- **批次 / 槽位**：`20270101-g42c` / `P13`
- **类别**：`D`（探索研发：`False`，真实需求：`False`）
- **入口**：`web/index.html`
- **当前阶段**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

同屏对比感知机、口袋算法（Pocket）、Adaline 最小均方与 L2 正则逻辑回归四种经典线性分类器的数值内核与 HTML5 Canvas 交互画板，支持实时加点重训与决策面可视化。

## 核心机制与 V2 实测结果

V2 修复了 R5 复现的未缩放特征上 Adaline 权重溢出至 1e271 的严重发散问题（引入基于 X^T X / n 谱范数的安全步长上限 0.9/lambda_max），并强制校验标签 y∈{-1,+1} 与 predict_linear 形状/有限性。

## 快速运行与复验

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

## 参照项目与差距分析

- https://github.com/JustGlowing/minisom/
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy

- 本作品针对上述参照项目的体量或通用抽象，实现了轻量级、零外部重依赖、可直接单命令复现与单测验证的独立教学/工程版本，并补齐了边界防护与对抗评审回归测试。

## 真实需求证据

- 无（非真实需求安全审计配额项）
