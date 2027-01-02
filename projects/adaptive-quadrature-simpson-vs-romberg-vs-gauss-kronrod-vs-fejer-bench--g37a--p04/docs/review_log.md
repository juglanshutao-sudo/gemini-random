# 独立对抗评审与 V0–V3 迭代日志 (P04)

- **项目**: `adaptive-quadrature-simpson-vs-romberg-vs-gauss-kronrod-vs-fejer-bench--g37a--p04`
- **批次**: `20261231-g37a`
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Numerical, R3 Visual/Stats)

## 1. 参照项目与差距分析（立项 V0）
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/hukenovs/chaospy

- **差距分析**: SciPy `quad` 仅封装 QUADPACK 难以跨族横向比较谱嵌套求积与自适应多项式求积的求值效率边界；本基准台在统一误差与求值计数口径下清晰刻画四引擎的适用区间。

## 2. 独立对抗评审发现与 V2 整改闭环
- **核心发现与修复**: R1 指出 V1 单一确定性被积函数无种子方差且堆管理为 O(k) 扫描；R2 指出缺少 tol<=0 校验且 Fejér-II 未复用嵌套节点导致约 2× 冗余求值；R3 指出 Panel D 中 Gauss-Kronrod 标签与数据点碰撞。V2 全部修复并完成视觉复验。
- **核心实现更新**: V2 将 Fejér Type-II 升级为真正复用旧节点的嵌套倍增求积（减少约 2× 函数求值）、采用堆驱动优先级队列替换 O(k) 线性扫描、引入 5 种子参数化被积函数族、补充 tol<=0 校验并优化 Panel D 引线防遮挡；实测 tol=1e-12 振荡族下 Fejér-II 仅 63 次求值（0.028 ms，误差 1.01e-16）完胜 Adaptive Simpson（7,553 次 / 1.690 ms），而端点奇异族下 Gauss-Kronrod 以 285 次求值（0.091 ms，误差 2.66e-15）居首，Romberg 退化至 16,385 次求值。

## 3. V3 验收核验
- **单元测试**: `PASS`
- **视觉/运行核验**: `passed_real_png_visual_inspection`
- **交付状态**: `completed_local_pending_remote_push`（受沙箱无 GitHub PAT 限制，完整多分支本地仓库已打包交付）
