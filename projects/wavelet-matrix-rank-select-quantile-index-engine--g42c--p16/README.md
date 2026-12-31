# 小波矩阵 (Wavelet Matrix) 静态索引引擎 (Access / Rank / Select / Quantile / RangeFreq)

- **批次 / 槽位**：`20270101-g42c` / `P16`
- **类别**：`G`（探索研发：`False`，真实需求：`False`）
- **入口**：`src/wavelet_matrix.py`
- **当前阶段**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

支持 O(log sigma) 随机访问、前缀计数 rank、第 k 次出现定位 select、区间第 k 小 quantile 与二维值域频次统计 range_freq 的紧凑小波矩阵静态索引引擎。

## 核心机制与 V2 实测结果

V2 补齐了 R5 指出的 P0 缺失接口 select(symbol, k)（基于前缀和二分 select0/select1 反向回溯）与 range_freq(l, r, lower, upper)（差分上界递归统计），并严格拒绝 bool 混入整数参数。

## 快速运行与复验

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

## 参照项目与差距分析

- https://github.com/grantjenks/python-sortedcontainers
- https://github.com/scipy/scipy
- https://github.com/numpy/numpy

- 本作品针对上述参照项目的体量或通用抽象，实现了轻量级、零外部重依赖、可直接单命令复现与单测验证的独立教学/工程版本，并补齐了边界防护与对抗评审回归测试。

## 真实需求证据

- 无（非真实需求安全审计配额项）
