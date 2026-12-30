# T-Square 与非对称毕达哥拉斯树分形工作室 (`t-square-pythagoras-tree-fractal-studio--gem25f2--p01`)

- **批次**：`20261230-gem-25f2`（槽位 `P01`）
- **类别**：`A` — 交互式数学/几何/物理可视化
- **入口文件**：`index.html`
- **独立评审人数**：1 名

## 简介
交互式渲染 T-Square 分形（解析并集面积 A(n)=4(1-(3/4)^n)→4、边界豪斯多夫维数 D=2）与非对称毕达哥拉斯树（可调倾斜角 θ 与递归深度，展示每层等面积守恒）。

## V0–V3 迭代与复验记录
- **V0**：完成与历史 384 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：完成可运行原型、自动化自检/数值验证脚本。
- **V2**：接受 1 名独立子智能体只读代码与方法学审查。
- **V3**：修复 V2 评审 #1 指出的 CRITICAL 数学错误：将 T-Square 并集面积解析公式修正为 A(n)=4(1-(3/4)^n)→4（原误写为 2-(3/4)^(n-1)→2），并通过 node --check 复验。

## 参考资料
- [T-square (fractal) — Wikipedia](https://en.wikipedia.org/wiki/T-square_(fractal))
- [Pythagoras tree (fractal) — Wikipedia](https://en.wikipedia.org/wiki/Pythagoras_tree_(fractal))
- [Fractal Geometry: Mathematical Foundations and Applications (Falconer)](https://www.wiley.com/en-us/Fractal+Geometry%3A+Mathematical+Foundations+and+Applications%2C+3rd+Edition-p-9781119942399)
