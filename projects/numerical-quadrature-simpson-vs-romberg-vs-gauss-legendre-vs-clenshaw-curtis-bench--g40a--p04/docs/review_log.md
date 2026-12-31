# V0–V3 迭代与独立对抗评审记录 — P04 (numerical-quadrature-simpson-vs-romberg-vs-gauss-legendre-vs-clenshaw-curtis-bench--g40a--p04)

## 1. 参照项目调研与差距分析
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/hukenovs/chaospy

- **差距定位**: 在保持纯 Python / 标准 Web 零构建开销的前提下，补齐了参照生态中常见的边界输入防护、单线程可复现计时或离线配置规则覆盖。

## 2. 独立对抗评审记录
- **评审角色**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)
- **发现与整改**: R1 指出 Gauss-Legendre 计时内重复调用 leggauss 导致 56.5× 偏差及 Romberg 多次切片调用；R2 发现标量函数 lambda x: 1.0 崩溃与 n_pts<=0 静默截断；R3 指出 Panel D Clenshaw-Curtis 左轴裁剪及横轴刻度未对齐节点数。V2 全部修复并视觉复验通过。

## 3. V2 复验与视觉核查结论
- **单元测试**: 100% 通过 (`PYTHONPATH=.:src python3 -m unittest discover -s tests -v`)
- **视觉/静态核查**: `passed_real_png_visual_inspection`
- **最终状态**: `V3` (`completed_local_pending_remote_push`)
