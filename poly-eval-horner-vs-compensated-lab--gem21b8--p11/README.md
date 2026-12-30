# 探索研发：病态根邻域多项式求值 Naive vs Horner vs 补偿 Horner (EFT) 精度与开销基准实验室

- **项目 ID**：`poly-eval-horner-vs-compensated-lab--gem21b8--p11`
- **所属批次**：`20261230-gem-21b8`（槽位 `P11`）
- **分类**：E — 探索性算法与基准研究
- **定位与评审**：探索研发（3 名独立评审，官方结论：`部分成立`）
- **入口文件**：`poly_eval_lab.py`

## 项目简介

12 种子可复现实验在病态重根多项式 (x-1)^d（d=5,7,9）邻域对比朴素幂次求值、标准 Horner 与 Graillat-Langlois-Louvet 补偿 Horner（TwoProd/TwoSum 无误差变换）的相对误差压缩比与 CPython 纯解释器开销边界。

## 运行与验证

运行 `python3 poly_eval_lab.py --self-test` 或 `python3 poly_eval_lab.py` 复现 12 种子基准与图表。

## V0–V3 迭代记录

- **V0**：完成历史 320 项目程序化零重叠查重、登记 lab/coordination 并从 main 切出独立工作分支 batch/20261230-gem-21b8。
- **V1**：完成核心算法/交互界面/安全规则与 12 种子基准脚本实现并通过首轮自测与图表渲染。
- **V2**：3 名独立评审一致确认 TwoProd/TwoSum（FMA 等价 Veltkamp 分裂）实现、Decimal 精确真值对照及「部分成立」结论诚实无误，并指出 1 处冗余三元表达式与建议显式使用 Decimal.from_float 精确转换二进制浮点输入。
- **V3**：清理冗余三元表达式并改用 Decimal.from_float 精确构建真值对照，重跑自测与 12 种子基准全量 PASS：d=9 精度提升 1.793×10¹⁶×（H1 通过，阈值 ≥10⁶×），CPython 耗时开销 11.99×（H2 未通过，阈值 ≤8.0×），官方结论诚实维持「部分成立」。

## 权威参照

- [Graillat, Langlois & Louvet (2009) — Algorithms for Accurate, Validated and Fast Polynomial Evaluation (JJIAM)](https://link.springer.com/article/10.1007/s13160-009-0010-2)
- [Ogita, Rump & Oishi (2005) — Accurate Sum and Dot Product (SIAM J. Sci. Comput.)](https://epubs.siam.org/doi/10.1137/030601818)
- [Nicholas J. Higham (2002) — Accuracy and Stability of Numerical Algorithms](https://epubs.siam.org/doi/book/10.1137/1.9780898718027)
