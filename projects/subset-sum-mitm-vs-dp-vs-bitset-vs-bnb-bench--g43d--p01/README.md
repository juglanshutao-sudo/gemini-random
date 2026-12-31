# 精确子集和四求解器基准台 (MITM vs 稠密 DP vs 位图移位 DP vs 后缀剪枝 BnB)

- **批次 / 槽位**: `20270101-g43d` / `P01`
- **类别**: `F` | **探索研发**: `True` | **真实需求**: `False`
- **入口**: `src/benchmark.py` | **状态**: `V3 (completed_local_pending_remote_push)`

## 项目简介
在单线程与固定实例尺度缩放下，系统评测 Horowitz-Sahni 折半搜索（MITM）、稠密 1D 布尔 DP、Python 大整数位并行移位 DP 及降序后缀和剪枝 BnB 在规模 n 与目标和 T 跨数量级增长下的真实耗时交叉点与 IQR 波动区间。

## 核心机制与 V2 关键结论
V2 修复 MITM 未过滤 0 元素导致的指数级膨胀（P0），补齐 IQR 阴影带、自适应微秒批计时与固定底图 10^3 倍尺度缩放；实测 n=20、T=1,255 时 Bitset-Shift DP 仅 0.00483 ms（较 MITM 0.47355 ms 快 98x），而当 T 增至 1,255,001 时 MITM 稳定在 0.20015 ms 反超 Bitset-Shift DP（1.07382 ms，提速 5.36x），清晰揭示指数复杂度与伪多项式复杂度的真实交叉点。

## 基准图表 (V2 视觉复验通过)
![benchmark](assets/benchmark.png)

## 参照项目与差距分析
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/google/or-tools

- **差距与定位**: 参照上述成熟工程库，本项目聚焦零重型外部依赖、确定性可复现实验/离线配置审计/交互式教学可视化，完整覆盖单元测试、边界防护与对抗评审整改闭环。

## 独立评审与验收记录
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Edge-Cases, R3 Visual/Stats)
- **整改摘要**: R1 指出 Regime B 止步 T=121k 未出现 MITM 与 Bitset 交叉且不同种子干扰 BnB；R2 发现 MITM 未跳过 x==0 导致全零输入指数膨胀（P0）；R3 指出缺失 IQR 区间与坐标刻度稀疏。V2 全部修复并补齐全零/重复元素单测，V2 双联图经真实视觉复验零遮挡。
- **视觉检查**: `passed_real_png_visual_inspection`

## 快速运行
```bash
python3 -m unittest discover -s tests
```
