# Nephroid 肾形线与平行光焦散反射几何工作室

- **项目 ID**：`nephroid-epicycloid-caustic-studio--gem22c9--p02`
- **所属批次**：`20261230-gem-22c9`（槽位 `P02`）
- **分类**：A — 分形几何与交互可视化
- **定位与评审**：标准独立研发项目（1 名独立评审）
- **入口文件**：`index.html`

## 项目简介

交互式 Nephroid 肾形线与圆杯平行光反射焦散（Catacaustic）工作室，精确绘制 x=a(3cos t-cos 3t), y=a(3sin t-sin 3t) 与焦散切线弦族包络，并实时对比解析弧长 24a、面积 12πa² 与数值积分结果。

## 运行与验证

在浏览器打开 `index.html` 即可交互体验。

## V0–V3 迭代记录

- **V0**：完成历史 336 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-22c9。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：独立评审 #1 核验参数曲线与圆杯焦散弦族包络对齐最大误差仅 7.92e-08，解析弧长 24a 与格林公式数值面积相对误差均低于 2e-07，Node.js 语法校验 PASS。
- **V3**：保持经高精度几何核验的肾形线焦散引擎与 PNG 导出，完成元数据与目录归档。

## 权威参照

- [Wolfram MathWorld — Nephroid](https://mathworld.wolfram.com/Nephroid.html)
- [MacTutor History of Mathematics — Nephroid](https://mathshistory.st-andrews.ac.uk/Curves/Nephroid/)
- [Wolfram MathWorld — Circle Catacaustic](https://mathworld.wolfram.com/CircleCatacaustic.html)
