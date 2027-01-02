# Review & Remediation Log — P14 (decision-tree-cart-vs-random-forest-oob-sim--g13s--p14)

- **Batch**: `20261230-g13s`
- **Review Coverage**: 1 independent reviewer (Interactive/Visual/Systems)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `not_applicable_library`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- 新增多重复随机打乱的 `permutation_importance` 实现，弥补仅依赖 MDI 基尼重要性的局限。
- 补充可直接运行的命令行入口（`python3 src/forest_sim.py`），支持一键运行 CART vs RF OOB 对比实验并输出结构化指标。

## Post-Remediation Verification

全部 V2 树集成与特征重要性单元测试 PASS：验证随机森林测试准确率与 OOB 估计高度吻合且稳定优于单棵过拟合 CART 树，置换重要性准确将真实信号特征排在纯噪声特征之前，CLI 演示入口可直接输出 JSON 评估报告。
