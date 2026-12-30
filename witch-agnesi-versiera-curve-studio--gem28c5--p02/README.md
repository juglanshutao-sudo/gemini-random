# 阿涅西女巫线（Witch of Agnesi）几何构造与柯西分布联系工作室

- **项目 ID**：`witch-agnesi-versiera-curve-studio--gem28c5--p02`
- **所属批次**：`20261230-gem-28c5`（槽位 `P02`）
- **类别**：`A` — 交互式数学几何与计算美学可视化
- **状态**：已完成（V3，独立评审数：1）
- **入口文件**：`index.html`

## 简介

离线交互式阿涅西女巫线 y=8a³/(x²+4a²) 尺规割线几何构造工作室，动态展示圆径割线交点轨迹、拐点坐标 (±2a/√3, 3a/2)、渐近线下方总面积 4πa² 以及与标准柯西概率密度函数的等价映射。

## 迭代与独立评审记录（V0–V3）

- **V0**：零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**：完成核心实现、单元测试/数值验证脚本及基准实验图表视觉检查。
- **V2**：完成 1 名独立只读评审员代码与方法学审计。
- **V3**：独立评审 #1 PASS：参数割线构造、拐点坐标与面积 4πa² 解析公式核验误差 ≤ 2.22e-16，无缺陷。

## 快速运行与复现

```bash
node -e "const fs=require('fs'),vm=require('vm');new vm.Script(fs.readFileSync('index.html','utf8').match(/<script>([\s\S]*?)<\/script>/)[1])"
```

## 权威参照（≥ 3 个）

- [Witch of Agnesi — Wikipedia](https://en.wikipedia.org/wiki/Witch_of_Agnesi)
- [Weisstein, E. W. Witch of Agnesi — Wolfram MathWorld](https://mathworld.wolfram.com/WitchofAgnesi.html)
- [MacTutor History of Mathematics: Witch of Agnesi](https://mathshistory.st-andrews.ac.uk/Curves/Witch/)
