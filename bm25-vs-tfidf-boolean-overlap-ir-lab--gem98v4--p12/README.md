# Okapi BM25 vs TF-IDF Cosine vs Raw TF vs Boolean Jaccard 12 种子词法检索对照实验

- **项目编号**：`bm25-vs-tfidf-boolean-overlap-ir-lab--gem98v4--p12`（批次 `20270101-gem-98v4` / 槽位 `P12`）
- **类别**：`D` — 探索性系统算法与鲁棒统计 12 种子对照实验
- **入口文件**：`experiment.py`
- **独立评审人数**：3 名（只读子智能体独立审查）
- **当前阶段**：`V3`（已完成并复验）
- **官方实验结论**：`已否证`

## 简介与核心结果

12 种子配对 t 检验（36 多词查询/种子，df=11, t_crit=2.201）：在异质长度语料（25–420 词）中，Okapi BM25（k1=1.5, b=0.75）NDCG@10=0.7268 仅显著优于未归一化 Raw TF（0.4633, t=60.30），却显著落后于 TF-IDF Cosine（0.9577, t=-34.51）与 Boolean Jaccard（0.9440, t=-26.98），揭示 BM25 在强背景噪声长文档下的长度惩罚不足。官方结论：已否证。

## 迭代与独立评审记录（V0–V3）

- **V0**：完成全历史 1,552 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**：组织 3 名独立只读子智能体逐行审查源码、边界条件与实验设计。
- **V3**：响应 3 名独立评审（Reviewer A/B/C）：收紧官方结论判定逻辑——当 BM25 在主工况下同时显著输给 TF-IDF Cosine 与 Boolean Jaccard 时诚实判定为「已否证」；Panel 2 将饱和的 MRR@10 替换为区分度更高的 MAP@10 并将图例置于柱顶上方避免遮挡；修正文档注释 40→36 条查询；12 种子复跑与视觉复验通过。

## 基准对比图

![Benchmark Plot](benchmark_plot.png)

## 真实权威参照

- [S. Robertson & H. Zaragoza (2009), The Probabilistic Relevance Framework: BM25 and Beyond, Foundations and Trends in IR](https://doi.org/10.1561/1500000019)
- [C. D. Manning, P. Raghavan & H. Schütze (2008), Introduction to Information Retrieval (Ch. 6 & 11)](https://nlp.stanford.edu/IR-book/)
- [K. Järvelin & J. Kekäläinen (2002), Cumulated Gain-Based Evaluation of IR Techniques (NDCG), ACM TOIS](https://doi.org/10.1145/582415.582418)
