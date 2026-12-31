# 彭罗斯太阳/星形罗宾逊代换拼砌工作室 (Penrose Substitution Tiling Studio)

- **批次 / 槽位**: `20270101-g40a` / `P10`
- **分类**: `A` | **探索研发**: `False` | **真实需求**: `False`
- **入口**: `web/index.html` | **阶段**: `V3` (`tests_passed: true`)

## 项目简介
基于黄金分割比例 φ 的罗宾逊三角形递归代换引擎与 HTML5 Canvas 交互画布，支持 Sun/Star 双初始轮盘、0–6 代实时细分与 SVG 矢量导出。

## 核心机制与 V2 关键指标
V2 修复超大/极小 radius 导致 penrose_svg 输出 inf/0 尺寸的缺陷（校验有限且 >=1.0 且不溢出），放开前端滑块 min=0 以支持 0 代初始轮盘，并补全黄金比例收敛与边界测试。

## 真实参照项目与差距分析
- https://github.com/pmiloslavsky/strange_attractor_visualizer
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy

- **差距与定位**: 对照上述工业级/学术级参照实现，本项目聚焦零外部重型依赖、确定性可复现（单线程 BLAS / 固定种子 / 离线零联网）与边界条件防御，适合教学剖析、CI 离线门禁或轻量嵌入式集成。

## 独立评审与整改摘要
- **评审覆盖**: 1 independent QA reviewer (R5)
- **整改结论**: R5 发现 penrose_svg 在 radius=1e308 / 0.01 时输出非法 SVG 尺寸及前端滑块缺失 0 代选项。V2 全部修复并通过单元测试与 node --check。

## 运行与验证
```bash
PYTHONPATH=.:src python3 -m unittest discover -s tests -v
```
