# 压缩位图集合交集探索实验：WAH vs RoaringLite / Dense Bitset / Sorted Array

- **项目编号**：`wah-bitmap-vs-roaring-dense-set-ops-lab--gem78a3--p13`
- **所属批次**：`20270101-gem-78a3`（P13）
- **类别**：E · 探索研发与统计基准实验
- **当前阶段**：V3（已完成）
- **独立评审人数**：3
- **官方实验结论**：`有条件成立`

## 项目简介

12 种子（3001–3012，全域 U=262,144）压缩位图内存与交集耗时对照实验（交集基数 100% 精确核验）。WAH 在聚簇 1% 分布上内存（127.7B vs 5268.4B, t=-197.666）与耗时（0.0163ms vs 0.1362ms, t=-11.227）均显著优于 RoaringLite；但在均匀稀疏 1% 与稠密 40% 上均劣于 RoaringLite（+10,368.2B 与确定性 +1,028.0B），诚实判定「有条件成立」。

## V3 评审修复与复验记录

响应三名独立评审意见：(1) 修复 `paired_t()` 零方差确定性分支，使 `dense_40pct` 恒定内存差 `+1028.0 B` 诚实标注 `significant=true, deterministic=true`；(2) 明确记录 RoaringLite（无 Run Container）与 U=2^18 L1 缓存尺度边界说明。复跑 12 种子实验并视觉复查图表，维持「有条件成立」。

## 权威参照

- [Wu, K. et al. (2006) Optimizing bitmap indices with efficient compression — ACM TODS](https://dl.acm.org/doi/10.1145/1132863.1132864)
- [Chambi, S. et al. (2016) Better bitmap performance with Roaring bitmaps — SPE](https://arxiv.org/abs/1402.6407)
- [Roaring Bitmaps Official Specification](https://roaringbitmap.org/)
