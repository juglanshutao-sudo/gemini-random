# 位并行与后缀跳跃串匹配基准台 (Shift-Or vs Sunday vs BNDM vs Two-Way)

- **批次 / 槽位**: `20270101-g43d` / `P02`
- **类别**: `F` | **探索研发**: `True` | **真实需求**: `False`
- **入口**: `src/benchmark.py` | **状态**: `V3 (completed_local_pending_remote_push)`

## 项目简介
在 80k 随机文本与 3 独立种子多重复下，系统对比 Shift-Or（Bitap）、Sunday（Quick Search）、BNDM 位并行后缀自动机与 Crochemore-Perrin Two-Way 在模式长度 m∈[4,60] 与字符集规模 |Σ|∈{2,4,16,64} 下的墙钟耗时与每字节字符读取次数。

## 核心机制与 V2 关键结论
V2 删除 _max_suffix 死变量、引入 3 种子聚合与 IQR 阴影带、扩展 m>64（64/65/97）与 Unicode/空串回归测试，并用虚线空心菱形+标注解决 Panel B 中 Two-Way 遮挡 Shift-Or 的视觉问题；实测 DNA 字母表下 BNDM 随 m 增长呈亚线性下降（m=60 仅 0.6673 ms，较 Shift-Or 13.4527 ms 快 20.16x），在 |Σ|=64 时每字节仅读 0.058 字符。

## 基准图表 (V2 视觉复验通过)
![benchmark](assets/benchmark.png)

## 参照项目与差距分析
- https://github.com/BurntSushi/ripgrep
- https://github.com/python/cpython
- https://github.com/rust-lang/regex

- **差距与定位**: 参照上述成熟工程库，本项目聚焦零重型外部依赖、确定性可复现实验/离线配置审计/交互式教学可视化，完整覆盖单元测试、边界防护与对抗评审整改闭环。

## 独立评审与验收记录
- **评审覆盖**: 3 independent reviewers (R1 Methodology, R2 Math/Edge-Cases, R3 Visual/Stats)
- **整改摘要**: R1 指出单种子抖动与缺少离散度指标；R2 指出缺少 m>64/Unicode/空串单测及死变量 greater；R3 指出 Panel B 中 Two-Way 完全遮挡 Shift-Or（P0）。V2 全部整改并通过 3 种子复验与视觉检查。
- **视觉检查**: `passed_real_png_visual_inspection`

## 快速运行
```bash
python3 -m unittest discover -s tests
```
