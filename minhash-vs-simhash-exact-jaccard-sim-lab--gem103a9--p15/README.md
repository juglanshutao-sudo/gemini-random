# 集合相似度估计（MinHash-128 vs MinHash-32 vs SimHash-64 代理）12 种子对照实验

- **项目编号**：`minhash-vs-simhash-exact-jaccard-sim-lab--gem103a9--p15`
- **所属批次**：`20270102-gem-103a9`（槽位 `P15`）
- **分类**：D（探索研发与对照实验）
- **入口文件**：`experiment.py`
- **迭代阶段**：V3（已完成）
- **独立评审数**：3
- **官方实验结论**：`成立`

## 项目简介

12 种子（合成集合对全范围 Jaccard 相似度基准）探索实验：验证 128 置换 MinHash 对精确 Jaccard 相似度的平均绝对误差 MAE=0.0311，显著低于 32 置换 MinHash（MAE=0.0608，t=−32.21）与 64 位 SimHash 余弦-Jaccard 代理估计器（MAE=0.1015，t=−104.74，df=11，t_crit=2.201）。官方结论：成立。

## V3 评审修复与复验

3 名独立评审（Reviewer-A/B/C）全部给出 PASS，核验配对 t 检验零误差复现与图表可视化无缺陷，冻结 V3。

## 权威参照（≥3）

- [Broder, A. Z. (1997): On the resemblance and containment of documents (SEQUENCES 1997)](https://doi.org/10.1109/SEQUEN.1997.666900)
- [Charikar, M. S. (2002): Similarity estimation techniques from rounding algorithms (STOC 2002)](https://doi.org/10.1145/509907.509965)
- [Leskovec, J., Rajaraman, A. & Ullman, J. D. (2020): Mining of Massive Datasets (Ch. 3 Finding Similar Items)](http://www.mmds.org/)
