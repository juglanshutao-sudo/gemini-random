# 数织/逻辑绘图行列传播 CSP 求解工作室 (Nonogram CSP Solver Studio)

- **批次 / 槽位**: `20270101-g40a` / `P11`
- **分类**: `B` | **探索研发**: `False` | **真实需求**: `False`
- **入口**: `web/index.html` | **阶段**: `V3` (`tests_passed: true`)

## 项目简介
结合行列约束传播与回溯搜索的 Nonogram/Picross 求解引擎与交互画布，支持手动点击填格、实时显示行列提示数与一键前端 CSP 自动求解。

## 核心机制与 V2 关键指标
V2 修复 verify_nonogram 将非法格值（-1/2/bool）误判为空格、line_possibilities 接受负线索或混合 0 线索崩溃的 P0 缺陷，并将前端 Auto-Solve 升级为真实 JS 行列传播求解器与完整提示数渲染。

## 真实参照项目与差距分析
- https://github.com/robx/pzprjs
- https://github.com/sabo2/pzprjs
- https://github.com/grantjenks/python-sortedcontainers

- **差距与定位**: 对照上述工业级/学术级参照实现，本项目聚焦零外部重型依赖、确定性可复现（单线程 BLAS / 固定种子 / 离线零联网）与边界条件防御，适合教学剖析、CI 离线门禁或轻量嵌入式集成。

## 独立评审与整改摘要
- **评审覆盖**: 1 independent QA reviewer (R5)
- **整改结论**: R5 查出 verify_nonogram 非法值漏检、line_possibilities 负线索越界及前端硬编码答案。V2 全部修复并升级为真实前端 CSP 传播求解。

## 运行与验证
```bash
PYTHONPATH=.:src python3 -m unittest discover -s tests -v
```
