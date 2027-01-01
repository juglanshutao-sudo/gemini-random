# 双样本 Wald SPRT vs 固定样本 / Pocock / O'Brien-Fleming 序贯 A/B 测试 12 种子对照实验

- **项目编号**：`sprt-wald-vs-fixed-sample-group-seq-abtest-lab--gem96t2--p12`
- **所属批次**：`20270101-gem-96t2` (`gem96t2` · `P12`)
- **类别**：`D` — 探索性统计与流式矩阵算法对照实验
- **入口文件**：`experiment.py`
- **阶段与状态**：`V3` · `已完成`
- **独立评审人数**：`3` 名
- **官方实验结论**：`成立`

## 项目概述

12 种子共享 CRN 双样本配对实验（p0=0.10, p1=0.125, α=0.05, β=0.10, N_fixed=2581）：V3 采用真双样本不一致对 McNemar-Wald SPRT，H1 平均样本量 ASN=1594.5±65.7（较固定样本节省 38.2%, t=52.0283；较 OBF-5 1809.5 显著更低, t=14.4556），H0 下 ASN=1458.9，实证功效 0.9187、一类错误 0.0453。官方结论：成立。

## V0–V3 迭代记录

- **V0**：完成全历史 1,520 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**：实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验并生成初始图表。
- **V2**：组织 3 名独立只读子智能体评审，逐行核查算法保真度、安全边界与实验统计严谨性。
- **V3**：响应 3 名独立评审（A/B/C，重大方法学修复）：彻底修正 V1 似然比抵消对照组导致退化为单样本检验的致命缺陷，重构为共享 CRN 流的真双样本不一致对 McNemar-Wald SPRT，补全 ASN ±1 SD 误差棒并消除右图图例重叠，12 种子重跑后结论真实稳健。

## 实验基准图表

![Benchmark Plot](benchmark_plot.png)

## 真实权威参照

- [A. Wald (1945), Sequential Tests of Statistical Hypotheses (Annals of Mathematical Statistics)](https://projecteuclid.org/journals/annals-of-mathematical-statistics/volume-16/issue-2/Sequential-Tests-of-Statistical-Hypotheses/10.1214/aoms/1177731118.full)
- [P. C. O'Brien & T. R. Fleming (1979), A Multiple Testing Procedure for Clinical Trials (Biometrics)](https://www.jstor.org/stable/2530245)
- [S. J. Pocock (1977), Group Sequential Methods in the Design and Analysis of Clinical Trials (Biometrika)](https://academic.oup.com/biomet/article/64/2/191/246148)
