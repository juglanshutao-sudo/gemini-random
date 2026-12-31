# 第 k 顺序统计量同层纯 Python 基准台 (Quickselect vs BFPRT vs Introselect vs Pure-Py Heapselect)

- **批次 / 槽位**：`20270101-g42c` / `P03`
- **类别**：`F`（探索研发：`True`，真实需求：`False`）
- **入口**：`src/benchmark.py`
- **当前阶段**：`V3`（`completed_local_pending_remote_push`）

## 项目简介

消除 C 扩展 heapq 与纯 Python 字节码的跨层失真，在同层纯 Python 下公平评测三路划分 Quickselect、BFPRT 五元组中位数、Introselect 深度兜底与纯 Python 局部二叉堆选择在规模 N∈[1000,16000] 与分位比 k/N∈[0.5%,50%] 下的真实渐近交叉。

## 核心机制与 V2 实测结果

V2 将 V1 中的 C 扩展 heapq 替换为同层纯 Python 最大/最小堆 sift-down 实现，并严格拒绝 bool 类型 k，Panel B 改用对数分位横轴；实测在 N=10000 下显现教科书级真实交叉：极端尾部 k=50 (0.5%) 下 Pure-Py Heapselect 仅 0.1990 ms [0.1962, 0.2046]，较 Quickselect 1.0022 ms 快 5.04×；而在中位数 k=5000 (50%) 下 Quickselect 1.4672 ms [1.0757, 2.5320] 与 Introselect 1.5095 ms 反超 Pure-Py Heapselect 3.7219 ms 达 2.54×（N=16000 下 Introselect 2.1668 ms vs Heapselect 6.5626 ms）。

## 基准对比图表

![Benchmark](assets/benchmark.png)

## 快速运行与复验

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

## 参照项目与差距分析

- https://github.com/scipy/scipy
- https://github.com/numpy/numpy
- https://github.com/grantjenks/python-sortedcontainers

- 本作品针对上述参照项目的体量或通用抽象，实现了轻量级、零外部重依赖、可直接单命令复现与单测验证的独立教学/工程版本，并补齐了边界防护与对抗评审回归测试。

## 真实需求证据

- 无（非真实需求安全审计配额项）
