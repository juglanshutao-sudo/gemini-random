# Karatsuba 分治多项式乘法引擎与朴素卷积性能基准器

- **项目编号**：`karatsuba-toom-poly-mult-engine--gem44p5--p16`（Batch `20261231-gem-44p5` / `P16`）
- **分类**：E — 经典算法引擎与零依赖命令行工具
- **入口文件**：`karatsuba_poly.py`
- **当前状态**：已完成（V3，独立评审数：1）

## 项目简介

零依赖 Python 精确整数/浮点 Karatsuba 分治多项式乘法与可调阈值混合求解器，内置与朴素 O(n²) 卷积的精确一致性验证及 n=1024 性能基准（20.7ms vs 65.1ms，3.14× 加速）。

## V0–V3 迭代与评审修复记录

- **V0**：与历史 688 个项目零重叠核验并在 `lab/coordination` 登记。
- **V1**：实现完整功能并运行单元测试 / 数值精度校验 / 12 种子实验。
- **V2**：通过 1 份独立子智能体严格评审。
- **V3**：V3 按评审 #2 意见加入 threshold = max(1, int(threshold)) 边界防护杜绝 threshold<=0 触发 RecursionError 并补充回归测试；--self-test 全通过（n=1024 实测 20.7ms vs 65.1ms，3.14× 加速）。

## 权威参考（≥3）

- [A. Karatsuba & Yu. Ofman, Multiplication of Many-Digital Numbers by Automatic Computers (1962)](https://en.wikipedia.org/wiki/Karatsuba_algorithm)
- [D. E. Knuth, The Art of Computer Programming Vol. 2: Seminumerical Algorithms](https://www-cs-faculty.stanford.edu/~knuth/taocp.html)
- [J. von zur Gathen & J. Gerhard, Modern Computer Algebra (Cambridge University Press)](https://www.cambridge.org/core/books/modern-computer-algebra/)
