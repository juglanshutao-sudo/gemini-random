# Folium of Descartes (笛卡尔叶形线) 交互几何工作室

- **批次 / 槽位**：`20261231-gem-72u6` / `P02`
- **分类**：A · 数学几何可视化、动力系统与混沌实验室
- **状态**：已完成（`V3`）
- **独立评审数**：1 名
- **入口文件**：`index.html`

## 项目简介

经典三次代数曲线 x³ + y³ = 3axy 交互实验室，支持参数 a 实时调节、斜渐近线 x + y + a = 0 绘制、叶环解析面积 3a²/2 与 Simpson 数值积分对照（误差 3.33e-15）及参数曲率校验（误差 1.80e-07 ~ 3.48e-06）。

## 实测验证结果

Simpson 叶环面积误差 3.33e-15，解析曲率误差 1.80e-07 ~ 3.48e-06。

## 独立评审与 V3 修复记录

- **V2 独立评审**：独立评审员 A 评 PASS（通过）：确认参数化 t=-1 奇点切分、渐近线方程、叶环 Simpson 面积误差 3.33e-15 与曲率精度均准确。
- **V3 修复与复验**：保留 V1 稳定核心，完成元数据、README 与目录归档复核。

## 参考资料

- [Wolfram MathWorld — Folium of Descartes](https://mathworld.wolfram.com/FoliumofDescartes.html)
- [MacTutor History of Mathematics — Folium of Descartes](https://mathshistory.st-andrews.ac.uk/Curves/Folium/)
- [Wikipedia — Folium of Descartes](https://en.wikipedia.org/wiki/Folium_of_Descartes)
