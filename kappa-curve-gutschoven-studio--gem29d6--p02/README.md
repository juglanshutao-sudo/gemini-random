# 古茨霍芬卡帕曲线（Kappa Curve）极坐标与 Barrow 切线几何工作室

- **项目 ID**：`kappa-curve-gutschoven-studio--gem29d6--p02`
- **所属批次**：`20261230-gem-29d6`（槽位 `P02`）
- **类别**：`A` — 交互式数学几何与计算美学可视化
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`index.html`

## 简介

离线交互式卡帕曲线 y²(x²+y²)=a²x²（极坐标 r=a·cotθ）几何工作室，实时展示水平渐近线 y=±a、参数探针切线及 Isaac Barrow 精确解析斜率 sin³θ/(cosθ(1+sin²θ))。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #1 PASS：极坐标与笛卡尔方程、渐近线及 Barrow 切线斜率公式经有限差分核验误差仅 1.02e-11，无缺陷。

## 快速运行与复现

```bash
node -e "const fs=require('fs'),vm=require('vm');new vm.Script(fs.readFileSync('index.html','utf8').match(/<script>([\s\S]*?)<\/script>/)[1])"
```

## 权威参照（≥ 3 个）

- [Kappa curve — Wikipedia](https://en.wikipedia.org/wiki/Kappa_curve)
- [Weisstein, E. W. Kappa Curve — Wolfram MathWorld](https://mathworld.wolfram.com/KappaCurve.html)
- [MacTutor History of Mathematics: Kappa Curve](https://mathshistory.st-andrews.ac.uk/Curves/Kappa/)
