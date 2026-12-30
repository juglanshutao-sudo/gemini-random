# 帕斯卡蜗线（Limaçon of Pascal）四态分岔与内环解析面积工作室

- **项目 ID**：`limacon-pascal-curve-bifurcation-studio--gem28c5--p01`
- **所属批次**：`20261230-gem-28c5`（槽位 `P01`）
- **类别**：`A` — 交互式数学几何与计算美学可视化
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`index.html`

## 简介

离线交互式帕斯卡蜗线 r(θ)=b+a cos(θ) 四态分岔可视化工作室，实时切换内环（b<a）、心形线（b=a）、凹陷（a<b<2a）与凸形（b≥2a）四种形态，同步计算总面积与内环精确积分面积。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #1 MINOR：核验极坐标方程、四态分岔阈值与内环面积解析积分精度达 1e-13，确认数值精确并记录心形线边界容差说明。

## 快速运行与复现

```bash
node -e "const fs=require('fs'),vm=require('vm');new vm.Script(fs.readFileSync('index.html','utf8').match(/<script>([\s\S]*?)<\/script>/)[1])"
```

## 权威参照（≥ 3 个）

- [Limaçon — Wikipedia](https://en.wikipedia.org/wiki/Lima%C3%A7on)
- [Weisstein, E. W. Limaçon — Wolfram MathWorld](https://mathworld.wolfram.com/Limacon.html)
- [MacTutor History of Mathematics: Limaçon of Pascal](https://mathshistory.st-andrews.ac.uk/Curves/Limacon/)
