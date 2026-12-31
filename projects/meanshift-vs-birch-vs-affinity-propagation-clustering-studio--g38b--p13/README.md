# 非指定簇数聚类三算法交互工作室 (Mean-Shift vs BIRCH CF-Tree vs Affinity Propagation)

- **批次 / 槽位**: `20261231-g38b` / `P13`
- **分类**: `D` | **探索研发**: `False` | **真实需求**: `False`
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口**: `web/index.html`

## 简介
聚焦免预先指定 K 值的三类聚类算法（Mean-Shift 核密度寻峰、BIRCH CF-Tree 层次微簇与 Affinity Propagation 消息传递）的 Python 实现与 HTML5 Canvas 交互实验台。

## 核心机制与 V2 整改实测
V2 彻底重写 web/app.js 消除 V1 占位存根，在浏览器端真实运行 Mean-Shift、BIRCH 与 Affinity Propagation 聚类并实时绘制簇划分与质心/代表点，同时为 Python 内核补齐空输入与参数边界防护。

## 参照项目与差距分析
- https://github.com/JustGlowing/minisom/
- https://github.com/numpy/numpy
- https://github.com/scipy/scipy

**差距分析**: 通用 ML 库隐藏了 Mean-Shift 带宽、BIRCH 半径阈值与 AP 阻尼/偏好参数对簇数涌现的直观影响；本工作台提供透明可调的交互实验界面与纯 Python 核。

## 独立对抗评审摘要
- **评审覆盖**: 1 independent adversarial reviewer (R5 Functional & Code QA)
- **视觉检查**: `blocked_by_sandbox_chromium_zygote`
- **结论**: R5 指出 V1 的 web/app.js 仅渲染原始散点未执行真实聚类（P0）且 Python 内核对空数组崩溃（P1）。V2 完整实现前端三算法聚类与空输入防护并通过单测及 node --check 复验。

## 本地运行与测试
```bash
python3 -m unittest discover -s tests -v
```
