# 滑杆轨迹 (Glissette) 与星形线包络 (Astroid Envelope) 交互几何工作室

- **项目编号**：`glissette-sliding-rod-astroid-envelope-studio--gem89l4--p02`（Batch `20270101-gem-89l4` / 槽位 `P02`）
- **类别**：A — 经典曲线与交互几何工作室
- **当前阶段**：`V3`（已完成，独立评审：1 名）
- **入口文件**：`index.html`

## 概述
交互演示长度 L 的刚性滑杆沿双正交坐标轴滑动时，杆上定点描出的椭圆 Glissette x²/q² + y²/p² = 1 与滑杆族包络星形线 |x|^(2/3) + |y|^(2/3) = L^(2/3)，实时校验椭圆与星形线残差（~2.2e-16）与 Simpson 面积积分。V3 修正了副标题关于距轴端点距离与绝对值包络方程的表述。

## 迭代记录（V0 → V3）
- **V0**：完成历史 1,408 个项目零重叠查重并在 `lab/coordination` 分支登记。
- **V1**：完成核心实现与可复现验证脚本运行。
- **V2**：组织 1 名独立只读子智能体评审。
- **V3**：根据独立评审意见，修正副标题中杆上定点距离 (p, q=L-p) 语义表述及四象限通用星形线包络方程 |x|^(2/3)+|y|^(2/3)=L^(2/3)，并在 Node VM 复验残差 < 1e-12。

## 参考资料
- [Lawrence, J. D. (1972) — A Catalog of Special Plane Curves (Dover, Astroid & Glissette)](https://store.doverpublications.com/products/9780486602882)
- [Wolfram MathWorld — Astroid & Sliding Ladder Envelope](https://mathworld.wolfram.com/Astroid.html)
- [Lockwood, E. H. (1961) — A Book of Curves (Cambridge University Press)](https://doi.org/10.1017/CBO9780511569340)
