# 高木函数（Blancmange 布丁分形曲线）交互式无处可微分析工作室

- **项目 ID**: `takagi-blancmange-fractal-curve-studio--gem114m1--p01`
- **所属批次**: `20270102-gem-114m1`（槽位 `P01`）
- **分类**: A. 数学几何与混沌动力学可视化
- **当前状态**: 已完成（`V3`，独立评审 1 份）

## 简介与核心验证

交互式高木-Landsberg 分形曲线 T_w(x) = Σ w^n s(2^n x) 可视化工作室，实时支持缩放参数 w、迭代阶数 N 调节，并同步核验精确面积公式 ∫_0^1 T_w(x) dx = 1/(4-4w) 与函数自相似对称性。

## 运行与验证

在浏览器中打开 `index.html`

## V0–V3 迭代记录

- **V0**: 完成历史 1,808 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**: 完成核心源码、自测验证脚本及探索实验图表。
- **V2**: 完成 1 名独立只读子智能体评审。
- **V3**: 独立评审 #1 核验高木函数级数截断、精确面积积分公式与交互 Canvas 渲染无缺陷（PASS），完成最终元数据与目录归档。

## 权威参照

- [Takagi, T. (1903) — A Simple Example of the Continuous Function without Derivative, Proc. Phys.-Math. Soc. Japan](https://en.wikipedia.org/wiki/Blancmange_curve)
- [Lagarias, J. C. (2012) — The Takagi Function and Its Properties (arXiv:1112.4205)](https://arxiv.org/abs/1112.4205)
- [Wolfram MathWorld: Blancmange Function](https://mathworld.wolfram.com/BlancmangeFunction.html)
