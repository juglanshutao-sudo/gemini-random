# Barboza 4D 耦合反馈超混沌系统相空间与 QR Lyapunov 谱实验室

- **项目编号**：`barboza-2007-hyperchaos-lab--gem115n2--p14`
- **所属批次**：`20270102-gem-115n2`（Slot `P14`）
- **类别**：E. 动力系统、混沌与数据结构引擎
- **阶段与状态**：`V3` · `已完成`
- **入口文件**：`index.html`
- **独立评审数**：1 名独立只读子智能体

## 项目摘要

四维耦合反馈超混沌系统相空间投影（x-z / x-w）与双向量 QR 变分李雅普诺夫谱（λ₁, λ₂）实验室，自动依据实测符号区分 4D 超混沌（λ₁, λ₂ > 0）与单正指数混沌态；Python QR 验证 r=0.25（λ₁=+0.53785, λ₂=+0.02411）与 r=0.45（λ₁=+0.45086, λ₂=+0.10742）呈严格双正指数超混沌。

## 复现与验证

```bash
python3 verify_barboza.py
```

## 迭代记录（V0—V3）

- **V0**：完成历史 1,824 个项目零重叠查重并在 `lab/coordination` 分支完成第 115 批登记。
- **V1**：完成核心可运行实现、单元测试/自检脚本及探索项目 12 种子对照实验与基准图表生成。
- **V2**：完成 1 名独立只读子智能体评审。
- **V3**：根据独立评审 A 意见：将 verify_barboza.py 与 index.html 均升级为双向量 QR 变分法实时计算 (λ₁, λ₂)，移除硬编码「+」号与无条件「超混沌」标签，依据实测 (λ₁, λ₂) 动态输出动力学态并通过 Python/Node 双端复验。

## 权威参照（≥3）

- [Chen, A. et al. (2006) — Generating hyperchaotic Lü attractor via state feedback control, Physica A 364: 103–110](https://doi.org/10.1016/j.physa.2005.09.039)
- [Barboza, R. (2007) — Dynamics of a hyperchaotic Lorenz system, International Journal of Bifurcation and Chaos 17(12): 4285–4294](https://doi.org/10.1142/S0218127407019950)
- [Wolf, A. et al. (1985) — Determining Lyapunov exponents from a time series, Physica D 16(3): 285–317](https://doi.org/10.1016/0167-2789(85)90011-9)
