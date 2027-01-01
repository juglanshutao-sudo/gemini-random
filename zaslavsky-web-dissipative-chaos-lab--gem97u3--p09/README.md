# Zaslavsky Web Map 耗散混沌相空间与 Lyapunov 谱实验室

- **项目编号**：`zaslavsky-web-dissipative-chaos-lab--gem97u3--p09`
- **所属批次**：`20270101-gem-97u3`（槽位 `P09`，分类 `E` · 经典非线性混沌动力学与数据结构引擎）
- **入口文件**：`index.html`
- **探索研发**：否（1 名独立评审）
- **真实需求证据**：否
- **当前状态**：`V3 已完成`

## 核心摘要

交互式探索二维耗散 Zaslavsky 映射（旋转耗散映射）的奇异吸引子演化，配合 Python QR-Benettin 独立验证脚本精确检验雅可比行列式相空间收缩恒等式 λ₁+λ₂ = −Γ（ε=0.3/0.5/0.8 时 λ₁=+1.36169/+1.88406/+2.29108，恒等式残差 ≤ 2.58e-14）。

## V0—V3 迭代记录

- **V0**：完成全历史 1,536 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码并执行真实单元测试/基准实验。
- **V2**：完成 1 名独立只读子智能体逐行代码与实验复现评审。
- **V3**：独立评审（A）复跑 verify_zaslavsky.py 确认三组参数下 λ₁+λ₂ = −Γ 恒等式误差 ≤ 2.58e-14、相空间绘制与参数边界均正确，顺利通过。

## 权威参照（≥ 3 项）

- [G. M. Zaslavsky (1978), The Simplest Case of a Strange Attractor (Physics Letters A 69:145–147)](https://doi.org/10.1016/0375-9601(78)90195-0)
- [G. Benettin et al. (1980), Lyapunov Characteristic Exponents for Smooth Dynamical Systems (Meccanica)](https://doi.org/10.1007/BF02128236)
- [Scholarpedia — Zaslavsky Map](http://www.scholarpedia.org/article/Zaslavsky_map)
