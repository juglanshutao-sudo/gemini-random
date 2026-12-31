# Nielsen Spiral 尼尔森螺线（Si/Ci 积分）弧长与曲率交互工作室

- **项目编号**: `nielsen-spiral-curve-studio--gem68q2--p02`（批次 `20261231-gem-68q2` · 槽位 `P02`）
- **类别**: A · 经典数学曲线、微分几何与空间动力学可视化
- **入口文件**: `index.html`
- **探索研发**: 否
- **真实需求证据**: 否
- **独立评审人数**: 1 名（真实独立子智能体代码与数据核验）

## 项目简介

纯前端零依赖交互式尼尔森螺线（x(t)=a·Ci(t), y(t)=a·Si(t)）可视化工作室，内置复合 Simpson 数值积分计算正余弦积分，实时对比解析弧长 a·ln(t₂/t₁) 与数值弧长、解析曲率 κ(t)=t/a 与统一采样步数下的中心差分曲率（t₀=1..6 相对误差 <=0.00015%）。

## V0–V3 迭代与评审记录

- **V0**: 完成历史 1,072 项目零重叠查重与 `lab/coordination` 协调登记。
- **V1**: 完成核心源码/交互页面/多基线实验实现与首轮实测验证。
- **V2**: 独立评审员 A 评 PASS_WITH_FIXES：指出默认 t₀=4.0 处因 Simpson 步数 Math.ceil(t*16) 在 t-h 与 t+h 间发生偶数跳变，导致 fdCurvature 出现 129% 巨大误差。
- **V3**: 为 Si(t, n)、Ci(t, n)、nielsenPoint(t, a, n) 增加可选固定步数参数 n，并在 fdCurvature 中以统一 N=Math.max(40, Math.ceil((t+h)*16)) 计算三点差分；Node VM 复验 t₀=1.0/2.5/4.0/6.0 曲率相对误差降至 0.00000%~0.00015%。

## 权威参考资料

- [MathWorld — Nielsen's Spiral (Weisstein, E. W.)](https://mathworld.wolfram.com/NielsensSpiral.html)
- [NIST DLMF §6.2 — Sine and Cosine Integrals (Si, Ci)](https://dlmf.nist.gov/6.2)
- [Mathcurve — Nielsen's Spiral (Robert Ferréol)](https://mathcurve.com/courbes2d.gb/nielsen/nielsen.shtml)
