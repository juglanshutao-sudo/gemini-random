# Roaring Bitmap 混合容器集合运算引擎（Array / Bitset / Run）

- **项目 ID**：`roaring-bitmap-set-ops-engine--gem17d2--p16`
- **批次**：`20261230-gem-17d2`（槽位 `P16`）
- **类别**：`F` — 高性能数据结构与系统工具
- **入口文件**：`roaring_bitmap.py`
- **独立评审数**：1 名
## 项目简介

纯 Python 实现 32 位无符号整数 Roaring Bitmap 引擎，支持 16 位高键分块、Array（≤4096）↔ Bitset（>4096）自动转换、RunContainer 游程压缩、copy()、位集快路径与并/交/差/异或集合运算。

## V0–V3 迭代与独立评审闭环

- **V0**：零重叠查重（对照历史 256 项目）与 `lab/coordination` 登记。
- **V1**：完成核心功能实现、单元测试 / 数值校验与首轮实验运行。
- **V2（独立评审）**：独立评审 #2（MINOR）：确认 4096/4097 阈值、满块 65536 RunContainer 与 uint32 边界均正确；建议抽取共享 _container_bytes 计费函数、在 _binop 中保留 Run 压缩并补充 copy() 与差集运算。
- **V3（修复复验）**：抽取共享 _container_bytes、为 bitset-bitset 增加按字位运算快路径并在含 Run 输入的 _binop 中保留 RunContainer 优化、新增 copy() 与差集 __sub__，自测确认 3.87 bits/element 全通过。

## 真实权威参照

- [Chambi, Lemire, Kaser & Godin (2016) — Better Bitmap Performance with Roaring Bitmaps (Software: Practice and Experience)](https://arxiv.org/abs/1402.6407)
- [Lemire et al. (2016) — Consistently Faster and Smaller Compressed Bitmaps with Roaring (Run Containers)](https://arxiv.org/abs/1603.06549)
- [RoaringBitmap Format Specification](https://github.com/RoaringBitmap/RoaringFormatSpec)
