# 中国剩余定理 (CRT-Garner) vs 直接大整数模幂与滑窗基线加速对照实验

- **项目 ID**: `crt-garner-vs-direct-modexp-bigint-lab--gem109g6--p15`
- **批次 / 槽位**: `20270102-gem-109g6` / `P15`
- **类别**: `D` (探索研发与统计对照实验)
- **入口文件**: `experiment.py`
- **独立评审人数**: `3`
- **官方实验结论**: `成立`
- **当前阶段**: `V3 (已完成)`

## 项目概述

12 独立种子大整数模幂对照实验（512/1024/2048-bit RSA 私钥模幂，全部 4 算法对称 REPS=3 计时且逐种子 100% 精确一致）：C 级 pow() 下 CRT-Garner 相对直接模幂实现 3.02×（512b, t=108.62）、2.79×（1024b, t=64.35）与 3.45×（2048b, t=188.72）显著加速。官方结论：【成立】。

## 实验基准图表

![Benchmark Plot](./benchmark_plot.png)

## V0—V3 迭代记录

- **V0**: 完成全历史 1,728 项目零重叠立项、真实权威参照调研与核心技术规格冻结。
- **V1**: 实现完整可运行核心源码、交互页面/CLI 审计器/求解器或 12 种子对照实验。
- **V2**: 组织 3 名独立只读子智能体评审，逐行核查算法保真度、安全边界与统计严谨性。
- **V3**: 应用 3 名独立评审修复：将 4 个基线统一为对称 REPS=3 计时；新增可达的「已否证」结论分支；在 results.json 中明确记录 RFC 8017 密钥预计算摊销、非密码学基准随机种子、C 级 vs 纯 Python 参考基线分层及 1024-bit Karatsuba 阈值波动说明。

## 权威参照

- [RFC 8017: PKCS #1 v2.2 RSA Cryptography Specifications (CRT Form)](https://datatracker.ietf.org/doc/html/rfc8017)
- [Menezes, van Oorschot & Vanstone (1996): Handbook of Applied Cryptography (Chapter 14: Garner's Algorithm)](https://cacr.uwaterloo.ca/hac/)
- [Quisquater & Couvreur (1982): Fast Decipherment Algorithm for RSA Public-Key Cryptosystem (Electronics Letters)](https://doi.org/10.1049/el:19820617)
