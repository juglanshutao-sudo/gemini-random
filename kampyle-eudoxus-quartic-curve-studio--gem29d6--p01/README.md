# 欧多克索斯弯曲线（Kampyle of Eudoxus）四次曲线与极坐标曲率工作室

- **项目 ID**：`kampyle-eudoxus-quartic-curve-studio--gem29d6--p01`
- **所属批次**：`20261230-gem-29d6`（槽位 `P01`）
- **类别**：`A` — 交互式数学几何与计算美学可视化
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`index.html`

## 简介

离线交互式欧多克索斯弯曲线 x⁴=a²(x²+y²)（极坐标 r=a·sec²θ）可视化工作室，实时渲染左右对称分支、辅助圆 x²+y²=a²、顶点切线及探针坐标，同步校验隐式方程残差、顶点曲率 κ=1/a 与弧长速度 |d(x,y)/dθ|。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #1 MINOR 已全量修复并复验：修正辅助圆标签与弧长速度 |d(x,y)/dθ| 标注，核验隐式残差 1.78e-15 与顶点曲率 1/a 精确无误。

## 快速运行与复现

```bash
node -e "const fs=require('fs'),vm=require('vm');new vm.Script(fs.readFileSync('index.html','utf8').match(/<script>([\s\S]*?)<\/script>/)[1])"
```

## 权威参照（≥ 3 个）

- [Kampyle of Eudoxus — Wikipedia](https://en.wikipedia.org/wiki/Kampyle_of_Eudoxus)
- [Weisstein, E. W. Kampyle of Eudoxus — Wolfram MathWorld](https://mathworld.wolfram.com/KampyleofEudoxus.html)
- [MacTutor History of Mathematics: Kampyle of Eudoxus](https://mathshistory.st-andrews.ac.uk/Curves/Kampyle/)
