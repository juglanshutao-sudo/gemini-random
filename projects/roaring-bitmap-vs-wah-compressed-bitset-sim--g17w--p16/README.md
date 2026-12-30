# Roaring Bitmap（Array/Bitmap/Run 三容器）vs WAH 游程压缩位图仿真引擎

- **批次 / 槽位**: `20261230-g17w` / `P16`
- **类别 / 标签**: `G` / 原创体验
- **阶段 / 状态**: `V3` (`completed_local_pending_remote_push`)
- **入口文件**: `src/bitmap_sim.py`
- **独立评审**: 1 独立交互与系统评审 (Interactive/Systems QA)
- **视觉复验**: `not_applicable_cli_tool`

## 项目简介

纯 Python 精准实现 Roaring Bitmap（Array、Bitmap、Run 三类 16-bit 容器自动切换与原生容器级并/交/差内核）与 Word-Aligned Hybrid（WAH 31-bit 游程压缩位图）及其完整原生集合运算，对比稀疏、聚簇与连续区间负载下的压缩字节率与集合吞吐。

## 核心机制

Roaring 直接在 Array/Bitmap/Run 容器间执行原生并交差与动态容器升级/降级（零 .to_set() 退化），WAH 采用 31-bit 游程字合并与 uint32 边界校验实现对称集合运算。

## V2–V3 实测结果与验收结论

全部单元测试 PASS（验证 Array/Bitmap/Run 全组合原生并交差与 Python set 100% 等价、WAH 游程压缩与集合运算精确一致及越界 uint32 拦截）。

## V2 独立对抗评审整改摘要

- 重写 RoaringBitmap 并/交/差为真正容器级原生内核（支持 Array/Bitmap/Run 全部组合与自动容器形态转换），彻底移除 V1 的 .to_set() 捷径。
- 补齐 WAHBitmap 完整 union/intersection/difference 集合运算与 uint32 范围校验。

## 参考项目与文献

- https://arxiv.org/abs/1402.6407
- https://arxiv.org/abs/1603.06549
- https://sdm.lbl.gov/~kewu/ps/LBNL-49626-tods.pdf
- https://roaringbitmap.org/
