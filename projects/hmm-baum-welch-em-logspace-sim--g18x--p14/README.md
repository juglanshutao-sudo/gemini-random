# 隐马尔可夫模型 (HMM) 对数域 Baum-Welch (EM) 训练与 Viterbi 模拟器

- **槽位 / 批次**: `P14` / `20261230-g18x`
- **分类**: `E` | **探索研发**: `否` | **真实需求**: `否`
- **入口**: `src/hmm_em.py`
- **验收状态**: `V3`（`completed_local_pending_remote_push`；视觉核验: `not_applicable_cli_tool`）

## 简介

实现数值稳定的全对数域 Forward-Backward、Viterbi 解码与 Baum-Welch EM 参数学习算法，验证长序列下零下溢与对数似然严格单调不降。

## 核心机制

全面采用 logsumexp 运算规避长观测序列浮点下溢，并以严格概率归一化检查保证转移/发射矩阵随机性。

## V2–V3 实测结果与验收结论

V2 单元测试全通，验证长序列对数域无 NaN/下溢、EM 对数似然单调不降且 Viterbi 最优路径与穷举结果一致。

## V2 独立对抗评审整改摘要

- 加固零概率初始项的 log 保护（-inf 安全掩码）与空观测序列边界校验。
- 完善每轮 EM 后转移/发射矩阵行和归一化断言。

## 参考项目与文献

- https://www.cs.ubc.ca/~murphyk/Bayes/rabiner.pdf
- https://projecteuclid.org/journals/annals-of-mathematical-statistics/volume-41/issue-1/A-Maximization-Technique-Occurring-in-the-Statistical-Analysis-of-Probabilistic/10.1214/aoms/1177697196.short
- https://en.wikipedia.org/wiki/Baum%E2%80%93Welch_algorithm
