# 素性检验四算法基准与卡迈克尔对抗台 (6k±1 试除 vs Fermat vs 确定性 Miller-Rabin vs Baillie-PSW)

- **批次 / 槽位**: `20270101-g43d` / `P04`
- **类别**: `F` | **探索研发**: `True` | **真实需求**: `False`
- **入口**: `src/benchmark.py` | **状态**: `V3 (completed_local_pending_remote_push)`

## 项目简介
在 16–60 位随机素数（每档 n=20）与前 15 个卡迈克尔合数对抗集上，系统评测 6k±1 试除、三基 Fermat、12 基 64 位确定性 Miller-Rabin 与 Baillie-PSW（强基 2 + 强 Lucas）的延迟缩放与误报率。

## 核心机制与 V2 关键结论
V2 改为每档随机采样 20 个素数并加入微秒批计时与 IQR 区间，增加 bases 合法性校验、完全平方数/强伪素数/Lucas 伪素数及 2^64-59 单测，并在图表中标注 32 位以上跳过试除原因与原始误报计数；实测 60 位素数下 Baillie-PSW（55.645 us）较 12 基确定性 MR（98.984 us）快 1.78x 且二者对卡迈克尔合数均实现 0/15 (0.0%) 误报，而三基 Fermat 误报率高达 10/15 (66.67%)。

## 基准图表 (V2 视觉复验通过)
![benchmark](assets/benchmark.png)

## 参照项目与差距分析
- https://github.com/sympy/sympy
- https://github.com/gmpy2/gmpy2
- https://github.com/pyca/cryptography

- **差距与定位**: 参照上述成熟工程库，本项目聚焦零重型外部依赖、确定性可复现实验/离线配置审计/交互式教学可视化，完整覆盖单元测试、边界防护与对抗评审整改闭环。

## 独立评审与验收记录
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Edge-Cases, R3 Visual/Stats)
- **整改摘要**: R1/R3 指出仅取最大 5 素数存在抽样偏差且缺少 IQR 与原始分母标注；R2 指出 Fermat 未校验 bases 且测试缺少平方数/Lucas 伪素数。V2 全部补齐并通过视觉复验。
- **视觉检查**: `passed_real_png_visual_inspection`

## 快速运行
```bash
python3 -m unittest discover -s tests
```
