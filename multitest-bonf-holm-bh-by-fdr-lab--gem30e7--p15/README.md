# 多重假设检验（Bonferroni / Holm / BH / BY）独立与块相关 FDR/功效 12 种子实证研究

- **项目编号**: `multitest-bonf-holm-bh-by-fdr-lab--gem30e7--p15`
- **所属批次**: `20261230-gem-30e7` (`P15`)
- **类别**: `E` — 探索性多基线 12 种子科学实验研究
- **入口文件**: `experiment.py`
- **探索研发项目**: `是 (3 名独立评审)`
- **真实需求证据**: `否`
- **官方实验结论**: `成立`

## 简介

探索性 12 种子（3001–3012，每粒 80 次蒙特卡洛重复，m=200、m₁=20、α=0.05）多重假设检验基准研究，在独立稀疏信号与有符号块相关（ρ=0.75）两种制度下对比 Unadjusted、Bonferroni、Holm、Benjamini-Hochberg 与 Benjamini-Yekutieli 的 FWER、经验 FDR 与统计功效。

## 迭代与独立评审复验（V0–V3）

- **V0**: 零重叠立项查重与 `lab/coordination` 协调登记。
- **V1**: 实现核心程序与验证脚本/基准测试并完成首轮运行验证。
- **V2**: 组织 3 名独立只读子智能体执行代码、安全性与方法学审计。
- **V3**: 3 名独立评审全部 PASS 且逐位复现：独立制度下 BH 功效 0.599（超 Holm 0.325 达 +84.4%）且 FDR=0.0468<=0.05；块相关制度下 BH 功效 0.613（超 Holm 0.332 达 +84.4%）且 FDR=0.0391<=0.05，BY 功效降至 0.343/0.331，诚实结论：成立。

## 权威参考资料

- [Benjamini, Y. & Hochberg, Y. (1995). Controlling the False Discovery Rate. JRSS-B, 57(1), 289-300.](https://doi.org/10.1111/j.2517-6161.1995.tb02031.x)
- [Benjamini, Y. & Yekutieli, D. (2001). The control of the false discovery rate in multiple testing under dependency. Annals of Statistics, 29(4).](https://doi.org/10.1214/aos/1013699998)
- [Holm, S. (1979). A Simple Sequentially Rejective Multiple Test Procedure. Scandinavian Journal of Statistics, 6(2), 65-70.](https://www.jstor.org/stable/4615733)
