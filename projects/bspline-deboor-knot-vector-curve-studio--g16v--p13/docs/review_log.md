# Review & Remediation Log — P13 (bspline-deboor-knot-vector-curve-studio--g16v--p13)

- **Batch**: `20261230-g16v`
- **Review Coverage**: 1 independent adversarial reviewer (Interactive & Systems)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `blocked_by_sandbox_chromium_zygote`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 在 Python 与 JS 中均补齐真正的 O(p²) 迭代 de Boor 求值器（de_boor_eval_point / deBoor），消除高阶 O(2^p) 递归开销与文档名实不符。
- 前端控制点改用归一化比例坐标防窄屏裁剪，迁移至 Pointer Events 兼容触控并新增 Reset Control Points 按钮；后端增加自定义 knots 长度与单调性校验。

## Post-Remediation Verification

Python 单元测试 2/2 通过（验证单位分解、端点插值、de Boor 与 Cox-de Boor 1e-9 精度对拍及非法节点向量拒检），index.html 通过 node --check。
